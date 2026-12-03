/**
 * Recalled memories as context for an LLM, and the combined answer (Recallic's measured setup for an AI).
 *
 *     const text = await mem.context("Where do I live?");                 // ready to put in a prompt
 *     const res = await mem.answer("Where do I live?", (system, user) => myLlm(system, user));
 *     res.answer; res.source;                                              // "llm" | "recallic" | "none"
 *
 * Measured on facts that change over time (held-out, 71 questions, gpt-4o-mini): recall keeps its memories even when
 * Recallic's own check declines (keep_on_decline), every memory is dated, and the context says a fact stays true until
 * a later memory changes it. answer() asks your LLM first and, when it says it does not know, uses Recallic's own
 * checked answer if its reader is confident (margin >= 0). Correct / wrong of 71: answer() 61 / 2, context() 53 / 1.
 */

export const VALIDITY = "(Each memory is dated. A fact stays true until a later memory changes it.)";
export const HEADER = "Things this user told you before (newest facts win; use only what bears on their message):";
export const UNSURE_NOTE = "Recallic is not sure these answer the message: if none of them does, say you don't have a record of it rather than guess.";
export const NO_RECORD = "None of this user's earlier messages answers their latest message. If it depends on something they would have told you before, say you don't have a record of it rather than guess.";
export const ANSWER_SYSTEM = "You answer questions about a user's conversations using only the memories provided. If the memories do not contain the answer, reply exactly: I don't know. Otherwise answer in a short phrase.";
export const MIN_MARGIN = 0;

const DECLINES = /^\s*(?:i (?:don'?t|do not) know|i (?:don'?t|do not) have (?:a |any )?record|unknown\b)/i;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export type Llm = (system: string, user: string) => string | Promise<string>;
export interface Combined { answer: string | null; source: "llm" | "recallic" | "none" }

function day(ts: unknown, iso = false): string {
    const n = Number(ts);
    if (ts === null || ts === undefined || !Number.isFinite(n)) return "";
    const d = new Date(n * 1000);
    if (iso) return d.toISOString().slice(0, 10);
    return `${String(d.getUTCDate()).padStart(2, "0")} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

/** A recall result (ideally made with keepOnDecline: true) as text for an LLM. */
export function formatContext(out: any, limit = 10, header = HEADER): string {
    const memories: any[] = out?.memories ?? [];
    if (!memories.length) return NO_RECORD;
    const lines = [header, VALIDITY];
    for (const m of memories.slice(0, limit)) {
        const when = day(m.timestamp);
        lines.push(`- ${when ? `[${when}] ` : ""}${m.content_resolved || m.content || ""}`);
    }
    const computed = out.computed_answer;
    if (computed?.text) lines.push(`Worked out from these memories: ${computed.text} (${out.receipt?.computed ?? ""}).`);
    if (out.status !== "CONSISTENT") lines.push(UNSURE_NOTE);
    return lines.join("\n");
}

/** The LLM's reply says it does not know. */
export function llmDeclined(text: string | null | undefined): boolean {
    return !(text ?? "").trim() || DECLINES.test(text ?? "");
}

/** Recallic's own checked answer, when recall answered and its reader is confident enough. */
export function recallicAnswer(out: any, minMargin = MIN_MARGIN): string | null {
    const ans = out?.answer;
    if (out?.status !== "CONSISTENT" || !ans?.text) return null;
    return ans.margin !== null && ans.margin !== undefined && Number(ans.margin) >= minMargin ? ans.text : null;
}

/** The LLM's answer; if it declined, Recallic's own confident answer; else no answer. */
export function combine(llmText: string | null | undefined, out: any, minMargin = MIN_MARGIN): Combined {
    if (!llmDeclined(llmText)) return { answer: (llmText as string).trim(), source: "llm" };
    const own = recallicAnswer(out, minMargin);
    return own ? { answer: own, source: "recallic" } : { answer: null, source: "none" };
}

/** The exact memory block measured with ANSWER_SYSTEM. */
export function answerPromptMemories(out: any, limit = 10): string {
    const lines = (out?.memories ?? []).slice(0, limit).map((m: any) => {
        const d = day(m.timestamp, true);
        return `- ${d ? `[${d}] ` : ""}${m.content_resolved || m.content || ""}`;
    });
    return "Memories:\n" + (lines.length ? `${VALIDITY}\n${lines.join("\n")}` : "(none)");
}
