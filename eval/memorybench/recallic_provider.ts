/**
 * Recallic (https://www.recallic.com): agent memory that stores and searches without LLM calls.
 *
 * Talks to a self-hosted Recallic server through the official `recallic` SDK. Needs:
 *   RECALLIC_API_KEY  a service (or admin) key, so each run question can be its own user (containerTag)
 *   RECALLIC_URL      server URL (default http://127.0.0.1:8000)
 *
 * Neutral by design: no custom answer or judge prompt (MemoryBench's defaults are used). Every message of every session
 * is stored as said, with its session date; search returns the top `limit` memories as {content, date, speaker}.
 * Recall uses keepOnDecline, as Recallic recommends for an AI caller: when Recallic's own answer check finds nothing
 * that answers, the memories are still returned and the answering model decides.
 */
import { Memory } from "recallic"
import type {
  Provider,
  ProviderConfig,
  IngestOptions,
  IngestResult,
  SearchOptions,
  IndexingProgressCallback,
} from "../../types/provider"
import type { UnifiedSession } from "../../types/unified"
import { logger } from "../../utils/logger"

const AGENT_ID = "memorybench"
const MAX_CHARS = 20000  // Recallic's API limit per stored message

/** An over-long message as consecutive parts of at most MAX_CHARS, split at whitespace; nothing is dropped. */
function parts(text: string): string[] {
  const out: string[] = []
  let rest = text
  while (rest.length > MAX_CHARS) {
    let cut = rest.lastIndexOf(" ", MAX_CHARS)
    if (cut < MAX_CHARS / 2) cut = MAX_CHARS  // no space near the end: hard cut
    out.push(rest.slice(0, cut))
    rest = rest.slice(cut).trimStart()
  }
  if (rest) out.push(rest)
  return out
}

function epochSeconds(iso: string | undefined, offset: number): number | undefined {
  if (!iso) return undefined
  const ms = Date.parse(iso)
  // keep the order of messages within a session: one second apart
  return Number.isNaN(ms) ? undefined : Math.floor(ms / 1000) + offset
}

export class RecallicProvider implements Provider {
  name = "recallic"
  concurrency = { default: 4 }  // a local server: a few requests at a time
  private client: Memory | null = null

  async initialize(config: ProviderConfig): Promise<void> {
    if (!config.apiKey) throw new Error("RECALLIC_API_KEY is not set")
    const baseUrl = config.baseUrl || "http://127.0.0.1:8000"
    this.client = new Memory({ apiKey: config.apiKey, baseUrl })
    logger.info(`Initialized Recallic provider (${baseUrl})`)
  }

  async ingest(sessions: UnifiedSession[], options: IngestOptions): Promise<IngestResult> {
    if (!this.client) throw new Error("Provider not initialized")
    const ids: string[] = []
    for (const session of sessions) {
      const date = session.metadata?.date as string | undefined
      const items = session.messages
        .filter((m) => m.content && m.content.trim())
        .flatMap((m, i) => parts(m.content).map((content) => ({
          content,
          timestamp: epochSeconds(m.timestamp || date, i),
          metadata: { speaker: m.speaker || m.role, session_id: session.sessionId },
        })))
      if (!items.length) continue
      const out = await this.client.storeMany(items, { userId: options.containerTag, agentId: AGENT_ID })
      for (const r of out.results) if (r.memory_id !== undefined) ids.push(String(r.memory_id))
    }
    return { documentIds: ids }
  }

  async awaitIndexing(
    result: IngestResult,
    _containerTag: string,
    onProgress?: IndexingProgressCallback
  ): Promise<void> {
    // Recallic indexes during the store call: everything is searchable when it returns
    const ids = result.documentIds || []
    onProgress?.({ completedIds: ids, failedIds: [], total: ids.length })
  }

  async search(query: string, options: SearchOptions): Promise<unknown[]> {
    if (!this.client) throw new Error("Provider not initialized")
    const out = await this.client.recall(query, {
      userId: options.containerTag,
      agentId: AGENT_ID,
      limit: options.limit || 10,
      keepOnDecline: true,
    })
    const memories = (out?.memories ?? []) as Array<Record<string, any>>
    return memories.map((m) => ({
      content: m.content,
      date: m.timestamp ? new Date(m.timestamp * 1000).toISOString().slice(0, 10) : undefined,
      speaker: m.metadata?.speaker,
    }))
  }

  async clear(containerTag: string): Promise<void> {
    // Each run question is its own user (containerTag) and MemoryBench never reuses one; nothing to clear.
    logger.info(`Recallic: nothing to clear for ${containerTag}`)
  }
}

export default RecallicProvider
