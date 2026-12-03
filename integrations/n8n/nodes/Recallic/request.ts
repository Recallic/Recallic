import type { IDataObject, IHttpRequestOptions } from 'n8n-workflow';

/** What Recallic says when none of its memories answers the question. */
export const NO_RECORD_MESSAGE =
	"No stored memory answers this. Recallic declined rather than return near-misses; do not guess about the user's past.";

/** Read with any recalled memories: they are dated, and an older fact still holds unless a newer one changes it. */
export const VALIDITY_NOTE = '(Each memory is dated. A fact stays true until a later memory changes it.)';

/** What the output says when Recallic declined but kept its memories (keep_on_decline). */
export const NOT_SURE_MESSAGE =
	"Recallic is not sure these answer the message: if none of them does, say you don't have a record of it rather than guess.";

export type RecallMode = '' | 'cautious' | 'cautious_lite' | 'balanced' | 'helpful';

export interface StoreParams {
	content: string;
	userId?: string;
	agentId?: string;
	memoryType?: 'private' | 'shared';
}

export interface RecallParams {
	query: string;
	userId?: string;
	agentId?: string;
	limit?: number;
	mode?: RecallMode;
	deep?: boolean;
	/** Return the memories even when Recallic declines (default true). */
	keepOnDecline?: boolean;
}

/** Drop empty values so the server applies its own defaults. */
function compact(body: IDataObject): IDataObject {
	const out: IDataObject = {};
	for (const [key, value] of Object.entries(body)) {
		if (value !== undefined && value !== null && value !== '') out[key] = value;
	}
	return out;
}

export function baseUrl(url: unknown): string {
	const value = typeof url === 'string' ? url.trim() : '';
	return (value || 'http://localhost:8000').replace(/\/+$/, '');
}

export function storeRequest(url: string, params: StoreParams): IHttpRequestOptions {
	return {
		method: 'POST',
		url: `${baseUrl(url)}/memory/store`,
		json: true,
		// Never follow redirects: the X-API-Key header would go to whatever host a redirect names.
		disableFollowRedirect: true,
		body: compact({
			content: params.content,
			user_id: params.userId,
			agent_id: params.agentId,
			memory_type: params.memoryType,
		}),
	};
}

export function recallRequest(url: string, params: RecallParams): IHttpRequestOptions {
	return {
		method: 'POST',
		url: `${baseUrl(url)}/memory/recall`,
		json: true,
		// Never follow redirects: the X-API-Key header would go to whatever host a redirect names.
		disableFollowRedirect: true,
		body: compact({
			query: params.query,
			user_id: params.userId,
			agent_id: params.agentId,
			limit: params.limit,
			mode: params.mode,
			deep: params.deep ? true : undefined,
			keep_on_decline: params.keepOnDecline ?? true,
		}),
	};
}

/** Recallic wraps every response as {status: "success", data: ...}. */
export function unwrap(response: unknown): IDataObject {
	const res = (response ?? {}) as IDataObject;
	return (res.data && typeof res.data === 'object' ? res.data : res) as IDataObject;
}

export function simplifyStore(data: IDataObject): IDataObject {
	return {
		status: data.status,
		memoryId: data.memory_id,
		conflicts: data.conflicts ?? [],
	};
}

/** A memory's date as "01 Mar 2024" (UTC), or '' when it has none. */
export function memoryDate(ts: unknown): string {
	const n = Number(ts);
	if (!Number.isFinite(n) || n <= 0) return '';
	return new Date(n * 1000).toLocaleDateString('en-GB', {
		day: '2-digit',
		month: 'short',
		year: 'numeric',
		timeZone: 'UTC',
	});
}

/**
 * Only a CONSISTENT recall is an answer (`answered: true`). On ABSTAINED / NO_MATCH, memories kept
 * with keep_on_decline are still returned, with a message that Recallic is not sure they answer;
 * without memories the output says plainly that there is no record.
 */
export function simplifyRecall(data: IDataObject): IDataObject {
	const answered = data.status === 'CONSISTENT';
	const answer = (data.answer ?? null) as IDataObject | null;
	const memories = (data.memories ?? []) as IDataObject[];
	const message = answered ? {} : { message: memories.length ? NOT_SURE_MESSAGE : NO_RECORD_MESSAGE };
	return {
		answered,
		status: data.status,
		answer: answered && answer ? (answer.text ?? null) : null,
		...message,
		...(memories.length ? { note: VALIDITY_NOTE } : {}),
		memories: memories.map((m) => ({
			id: m.id,
			content: m.content_resolved ?? m.content,
			date: memoryDate(m.timestamp),
			relevance: m.relevance,
			trust: m.trust,
			timestamp: m.timestamp,
		})),
		recallId: data.recall_id,
	};
}
