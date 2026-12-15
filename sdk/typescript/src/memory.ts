import { MemoryClient, MemoryConfig, RecallicError } from "./client";
import { ANSWER_SYSTEM, answerPromptMemories, combine, formatContext, Llm, MIN_MARGIN } from "./context";

export type MemoryType = "private" | "shared";

export interface StoreOptions {
    agentId?: string;
    memoryType?: MemoryType;
    /** Only honoured for service/admin keys. */
    userId?: string;
    metadata?: Record<string, unknown>;
    /** When the message was originally said (Unix seconds; server 0.2.5+). Default: now. */
    timestamp?: number;
    /** With a Recallic Spaces key (rs_...): the id of the space to write to. Default: the agent's own private space. */
    space?: string;
    /** Where the message came from (a file, URL, ticket, tool...); recall returns it with the memory. */
    source?: string;
}

export interface BatchItem {
    content: string;
    /** Unix seconds; default: now. */
    timestamp?: number;
    metadata?: Record<string, unknown>;
    memoryType?: MemoryType;
    /** Default: the `source` option of storeMany. */
    source?: string;
}

export interface StoreManyResult {
    stored: number;
    skipped_duplicates: number;
    /** One store result per item, in the order of the items. */
    results: Record<string, any>[];
}

export interface RecallOptions {
    limit?: number;
    agentId?: string;
    /** Only honoured for service/admin keys. */
    userId?: string;
    /** Re-read the candidates with a re-ranker: better when the answer is spread over several memories, slower. */
    deep?: boolean;
    /**
     * When recall declines (status "ABSTAINED"), still return the results it found, as low-confidence
     * (`answer` stays null). Check `status` before using them as an answer. Default: server setting (off).
     */
    keepOnDecline?: boolean;
    /**
     * How readily recall answers: "cautious" reads with a stricter reader (more "I don't know", fewer wrong answers to trick questions),
     * "cautious_lite" is cautious with a second, re-ranked try before it declines (fewer refusals, still declines most trick
     * questions), "balanced" is the default, "helpful" answers more counting / ordering / time questions (fewer refusals).
     * Default: server setting (recall.mode).
     */
    mode?: "cautious" | "cautious_lite" | "balanced" | "helpful";
    /**
     * With a Recallic Spaces key (rs_...): search only these space ids (one id or a list). Default: every space the key
     * can read, together; each memory then says its `space`. Memory dates are in the server's time zone (`timezone`).
     */
    spaces?: string | string[];
}

/** A space a Recallic Spaces key can use. */
export interface Space {
    id: string;
    name: string;
    level: "read" | "write" | "manage";
    can_delete: boolean;
    private: boolean;
}

export interface DecideOptions {
    /** Why it was chosen: short phrases. */
    reasons?: string[];
    /** What else was considered. */
    alternatives?: string[];
    /** Links, tickets or docs the decision came from. */
    sources?: string[];
    agentId?: string;
    memoryType?: MemoryType;
    /** Only honoured for service/admin keys. */
    userId?: string;
    /** With a Recallic Spaces key (rs_...): the id of the space the decision belongs to. */
    space?: string;
    metadata?: Record<string, unknown>;
    /** When it was decided (Unix seconds), for recording older decisions. Default: now. */
    timestamp?: number;
}

export interface Decision {
    memory_id: number;
    subject: string;
    choice: string;
    reasons: string[];
    alternatives: string[];
    sources: string[];
    /** The key that recorded it; with a Spaces key also its name and kind ("person" or "agent"). */
    decided_by: { id: string; name?: string; kind?: string };
    /** Unix seconds. */
    decided_at: number;
    /** The memory id of the decision that replaced it, or null when it is current. */
    replaced_by: number | null;
}

export interface DecisionGroup {
    subject: string;
    current: Decision;
    /** Oldest first; the last entry is `current`. */
    history: Decision[];
    /** Spaces keys: the space it belongs to. */
    space?: string;
    /** Other keys: the user it belongs to. */
    user_id?: string;
}

const q = (params: Record<string, string | number | undefined>) => {
    const entries = Object.entries(params).filter(([, v]) => v !== undefined) as [string, string][];
    return entries.length ? `?${new URLSearchParams(entries.map(([k, v]) => [k, String(v)]))}` : "";
};

export class Memory {
    private client: MemoryClient;

    constructor(config: MemoryConfig) {
        this.client = new MemoryClient(config);
    }

    store(content: string, opts: StoreOptions = {}) {
        return this.client.request("POST", "/memory/store", {
            content, agent_id: opts.agentId ?? "default_agent", memory_type: opts.memoryType ?? "private",
            user_id: opts.userId, metadata: opts.metadata, timestamp: opts.timestamp, space: opts.space || undefined,
            source: opts.source || undefined,
        });
    }

    /**
     * The spaces a Recallic Spaces key (rs_...) can use. Throws RecallicError on a server without Recallic Spaces or
     * with another kind of key.
     */
    async spaces(): Promise<Space[]> {
        const me = await this.client.request("GET", "/org/whoami");
        return me?.spaces ?? [];
    }

    /**
     * Store several messages in as few requests as possible (server 0.2.6+; an older server gets one store per
     * message). Same result as storing them one by one in time order; repeats are skipped.
     */
    async storeMany(items: (string | BatchItem)[], opts: Omit<StoreOptions, "metadata" | "timestamp"> = {}): Promise<StoreManyResult> {
        const rows: BatchItem[] = items.map((it) => (typeof it === "string" ? { content: it } : it));
        const results: Record<string, any>[] = [];
        for (let start = 0; start < rows.length; start += Memory.BATCH_SIZE) {
            const chunk = rows.slice(start, start + Memory.BATCH_SIZE);
            try {
                const out = await this.client.request("POST", "/memory/store_batch", {
                    items: chunk.map((r) => ({ content: r.content, timestamp: r.timestamp, metadata: r.metadata, memory_type: r.memoryType,
                                            source: r.source || opts.source || undefined })),
                    agent_id: opts.agentId ?? "default_agent", memory_type: opts.memoryType ?? "private", user_id: opts.userId,
                    space: opts.space || undefined,
                });
                results.push(...out.results);
            } catch (e) {
                if (!(e instanceof RecallicError) || (e.status !== 404 && e.status !== 405)) throw e;
                const byTime = chunk.map((r, i) => ({ r, i }))
                    .sort((a, b) => (a.r.timestamp ?? Infinity) - (b.r.timestamp ?? Infinity) || a.i - b.i);
                const done: Record<string, any>[] = new Array(chunk.length);
                for (const { r, i } of byTime) {
                    done[i] = await this.store(r.content, { ...opts, memoryType: r.memoryType ?? opts.memoryType,
                                                            metadata: r.metadata, timestamp: r.timestamp,
                                                            source: r.source || opts.source });
                }
                results.push(...done);
            }
        }
        const stored = results.filter((r) => r.status === "stored").length;
        return { stored, skipped_duplicates: results.length - stored, results };
    }

    /** Server api.max_batch_items. */
    static BATCH_SIZE = 100;

    recall(query: string, opts: RecallOptions = {}) {
        return this.client.request("POST", "/memory/recall", {
            query, limit: opts.limit ?? 10, agent_id: opts.agentId ?? "default_agent", user_id: opts.userId,
            deep: opts.deep, keep_on_decline: opts.keepOnDecline, mode: opts.mode,
            spaces: opts.spaces ? (typeof opts.spaces === "string" ? [opts.spaces] : [...opts.spaces]) : undefined,
        });
    }

    /**
     * Record a decision (needs a server with decision memory; an older one answers 404):
     *
     *     await mem.decide("orders database", "PostgreSQL", { reasons: ["we need transactions"], alternatives: ["MongoDB"] });
     *
     * A later decision on the same subject becomes the current one; the earlier one is kept as its history, not
     * deleted. Who decided is the key that records it (never taken from the request). Returns
     * { status, memory_id, subject, current (boolean), replaces (memory id or null), ... }.
     */
    decide(subject: string, choice: string, opts: DecideOptions = {}) {
        return this.client.request("POST", "/memory/decision", {
            subject, choice, reasons: opts.reasons ?? [], alternatives: opts.alternatives ?? [], sources: opts.sources ?? [],
            agent_id: opts.agentId ?? "default_agent", memory_type: opts.memoryType ?? "private", user_id: opts.userId,
            space: opts.space || undefined, metadata: opts.metadata, timestamp: opts.timestamp,
        });
    }

    /**
     * Recorded decisions with their history, latest first. Each group's `history` is oldest first and its last entry
     * is `current`. `subject`: only that subject's decisions; `spaces`: with a Spaces key, only these space ids.
     */
    async decisions(opts: { subject?: string; agentId?: string; userId?: string; spaces?: string | string[] } = {}): Promise<DecisionGroup[]> {
        const spaces = opts.spaces ? (typeof opts.spaces === "string" ? [opts.spaces] : [...opts.spaces]) : [];
        const params = new URLSearchParams();
        if (opts.subject) params.append("subject", opts.subject);
        if (opts.userId) params.append("user_id", opts.userId);
        if (!spaces.length) params.append("agent_id", opts.agentId ?? "default_agent");
        for (const s of spaces) params.append("spaces", s);
        const query = params.toString();
        return (await this.client.request("GET", `/memory/decisions${query ? `?${query}` : ""}`)) ?? [];
    }

    /**
     * Ask about a recorded decision ("why did we pick Postgres?", "are we still on Jenkins?", "what did we use before
     * Linear?"). Same result as recall(); when a recorded decision answered, `intent` is "decision", `answer.text` is
     * the answer (with who decided and when) and `decision` holds the decision and its history. With no matching
     * decision it is an ordinary recall.
     */
    why(question: string, opts: Pick<RecallOptions, "agentId" | "userId" | "spaces" | "limit"> = {}) {
        return this.recall(question, { limit: 5, ...opts });
    }

    /**
     * Recalled memories as text to put in an LLM prompt: dated, with "a fact stays true until a later memory changes
     * it", and kept even when Recallic itself is unsure (keepOnDecline), with a note saying so. See context.ts.
     */
    async context(query: string, opts: Omit<RecallOptions, "keepOnDecline"> = {}): Promise<string> {
        const out = await this.recall(query, { ...opts, keepOnDecline: true });
        return formatContext(out, opts.limit ?? 10);
    }

    /**
     * Answer with your LLM and Recallic together: llm(system, user) is asked first; when it says it does not know,
     * Recallic's own checked answer is used if its reader is confident. Measured on facts that change over time
     * (held-out, 71 questions, gpt-4o-mini): 61 right / 2 wrong, against 53 / 1 for the LLM alone.
     */
    async answer(question: string, llm: Llm, opts: Omit<RecallOptions, "keepOnDecline"> & { minMargin?: number; system?: string } = {}) {
        const limit = opts.limit ?? 10;
        const out = await this.recall(question, { ...opts, limit, keepOnDecline: true });
        if (!out?.memories?.length) return { answer: null, source: "none" as const, llmAnswer: null, recall: out };
        const text = await llm(opts.system ?? ANSWER_SYSTEM, `${answerPromptMemories(out, limit)}\n\nQuestion: ${question}\nAnswer:`);
        return { ...combine(text, out, opts.minMargin ?? MIN_MARGIN), llmAnswer: text, recall: out };
    }

    /** Mark which recalled memories were useful (trains the ranker). */
    feedback(recallId: string, relevantMemoryIds: number[], userId?: string) {
        return this.client.request("POST", "/memory/feedback", {
            recall_id: recallId, relevant_memory_ids: relevantMemoryIds, user_id: userId,
        });
    }

    /**
     * One-line feedback after a recall, so Recallic learns from use:
     *
     *     const out = await mem.recall("Where do I live?");
     *     await mem.used(out);                    // the first memory answered it
     *     await mem.used(out, out.memories[2]);   // or name the memories (or ids) your app actually used
     *
     * Recallic refits its ranking from this on a schedule and keeps a new fit only if it is better.
     */
    used(recall: { recall_id: string; memories?: { id: number }[] }, ...memories: ({ id: number } | number)[]) {
        const chosen = memories.length ? memories : (recall.memories ?? []).slice(0, 1);
        return this.feedback(recall.recall_id, chosen.map(m => (typeof m === "number" ? m : m.id)));
    }

    /** Feedback that nothing in this recall was useful. */
    noneUsed(recall: { recall_id: string }) {
        return this.feedback(recall.recall_id, []);
    }

    /** Memories worth keeping in mind for a new message (no question needed), each with the reason. */
    proactive(message: string, opts: { agentId?: string; limit?: number; userId?: string } = {}) {
        return this.client.request("POST", "/memory/proactive", {
            message, agent_id: opts.agentId ?? "default_agent", limit: opts.limit ?? 5, user_id: opts.userId,
        });
    }

    /** All memories in the open "recallic-memory" format. */
    export(userId?: string) {
        return this.client.request("GET", `/memory/export${q({ user_id: userId })}`);
    }

    /** Import a Recallic export, a Mem0 export (format "mem0") or text, one memory per line (format "text"). */
    importMemories(data: unknown, opts: { format?: "recallic" | "mem0" | "text"; agentId?: string; memoryType?: MemoryType; userId?: string } = {}) {
        return this.client.request("POST", "/memory/import", {
            format: opts.format ?? "recallic", data, agent_id: opts.agentId ?? "default_agent",
            memory_type: opts.memoryType ?? "private", user_id: opts.userId,
        });
    }

    /**
     * Replace a memory's text (server 0.2.7+). It is re-processed like a new store with its original time and
     * metadata (unless given); the old version is deleted with a receipt. The result's `memory_id` is the new id.
     */
    update(memoryId: number, content: string, opts: {
        userId?: string; metadata?: Record<string, unknown>; timestamp?: number; keepPrevious?: boolean; reason?: string;
    } = {}) {
        return this.client.request("PUT", `/memory/${memoryId}`, {
            content, user_id: opts.userId, metadata: opts.metadata, timestamp: opts.timestamp,
            ...(opts.keepPrevious ? { keep_previous: true, reason: opts.reason } : {}),
        });
    }

    /** Withdrawn statements (update with keepPrevious), latest first; memoryId: only the versions behind that memory. */
    corrections(opts: { memoryId?: number; userId?: string; limit?: number } = {}) {
        return this.client.request("GET", `/memory/corrections${q({
            memory_id: opts.memoryId, user_id: opts.userId, limit: opts.limit ?? 100 })}`);
    }

    /** What was on record at `at` (Unix seconds), statements withdrawn since included and marked. */
    known(at: number, opts: { userId?: string; limit?: number } = {}) {
        return this.client.request("GET", `/memory/known${q({ at, user_id: opts.userId, limit: opts.limit ?? 1000 })}`);
    }

    delete(memoryId: number, userId?: string) {
        return this.client.request("DELETE", `/memory/${memoryId}${q({ user_id: userId })}`);
    }

    timeline(limit = 50, userId?: string) {
        return this.client.request("GET", `/memory/timeline${q({ limit, user_id: userId })}`);
    }

    insights(userId?: string) {
        return this.client.request("GET", `/memory/insights${q({ user_id: userId })}`);
    }

    worldState(userId?: string) {
        return this.client.request("GET", `/memory/world-state${q({ user_id: userId })}`);
    }

    prediction(userId?: string) {
        return this.client.request("GET", `/memory/prediction${q({ user_id: userId })}`);
    }

    plan(userId?: string) {
        return this.client.request("GET", `/memory/plan${q({ user_id: userId })}`);
    }

    profile(userId?: string) {
        return this.client.request("GET", `/memory/profile${q({ user_id: userId })}`);
    }
}
