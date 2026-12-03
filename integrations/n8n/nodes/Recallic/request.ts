import type { IDataObject, IHttpRequestOptions } from 'n8n-workflow';

/** What Recallic says when none of its memories answers the question. */
export const NO_RECORD_MESSAGE =
	"No stored memory answers this. Recallic declined rather than return near-misses; do not guess about the user's past.";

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

/**
 * Only a CONSISTENT recall is an answer. On ABSTAINED / NO_MATCH the memories are dropped and the
 * output says plainly that there is no record, so a workflow or an AI agent does not treat a
 * near-miss as the answer.
 */
export function simplifyRecall(data: IDataObject): IDataObject {
	const answered = data.status === 'CONSISTENT';
	const answer = (data.answer ?? null) as IDataObject | null;
	const memories = answered ? ((data.memories ?? []) as IDataObject[]) : [];
	return {
		answered,
		status: data.status,
		answer: answered && answer ? (answer.text ?? null) : null,
		...(answered ? {} : { message: NO_RECORD_MESSAGE }),
		memories: memories.map((m) => ({
			id: m.id,
			content: m.content,
			relevance: m.relevance,
			trust: m.trust,
			timestamp: m.timestamp,
		})),
		recallId: data.recall_id,
	};
}
