// Runs the built node (dist/) with a minimal stand-in for n8n's IExecuteFunctions.
// Offline tests always run; with RECALLIC_URL and RECALLIC_SERVICE_KEY set, the node also talks to a
// live Recallic server through the credential's own `authenticate` and `test` definitions.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { Recallic } = require('../dist/nodes/Recallic/Recallic.node.js');
const { RecallicApi } = require('../dist/credentials/RecallicApi.credentials.js');
const {
	storeRequest,
	recallRequest,
	simplifyRecall,
	NO_RECORD_MESSAGE,
	NOT_SURE_MESSAGE,
	VALIDITY_NOTE,
} = require('../dist/nodes/Recallic/request.js');

const URL_ = process.env.RECALLIC_URL;
const KEY = process.env.RECALLIC_SERVICE_KEY;

/** Resolve the credential's `={{$credentials.x}}` header templates the way n8n does for this simple case. */
function authHeaders(credentials) {
	const headers = new RecallicApi().authenticate.properties.headers;
	return Object.fromEntries(
		Object.entries(headers).map(([k, v]) => [
			k,
			String(v).replace(/^=\{\{\$credentials\.(\w+)\}\}$/, (_, name) => credentials[name]),
		]),
	);
}

async function send(options, credentials) {
	const res = await fetch(options.url, {
		method: options.method,
		headers: { 'content-type': 'application/json', ...authHeaders(credentials) },
		body: options.body ? JSON.stringify(options.body) : undefined,
	});
	const body = await res.json();
	if (!res.ok) {
		const err = new Error(`HTTP ${res.status}: ${JSON.stringify(body)}`);
		err.httpCode = String(res.status);
		throw err;
	}
	return body;
}

function fakeContext(params, credentials, { transport = send, continueOnFail = false } = {}) {
	const requests = [];
	const items = Array.isArray(params) ? params : [params];
	return {
		requests,
		ctx: {
			getInputData: () => items.map(() => ({ json: {} })),
			getNodeParameter: (name, i, fallback) => {
				const v = items[i][name];
				if (v === undefined && fallback === undefined) throw new Error(`missing parameter ${name}`);
				return v === undefined ? fallback : v;
			},
			getCredentials: async (name) => {
				assert.equal(name, 'recallicApi');
				return credentials;
			},
			getNode: () => ({ name: 'Recallic', type: 'n8n-nodes-recallic.recallic', typeVersion: 1 }),
			continueOnFail: () => continueOnFail,
			helpers: {
				httpRequestWithAuthentication: async function (credType, options) {
					assert.equal(credType, 'recallicApi');
					requests.push(options);
					return transport(options, credentials);
				},
			},
		},
	};
}

const run = (params, credentials, opts) => {
	const { ctx, requests } = fakeContext(params, credentials, opts);
	return new Recallic().execute.call(ctx).then((out) => ({ out: out[0], requests }));
};

test('builds the store and recall requests', () => {
	const s = storeRequest('http://h:8000/', {
		content: 'hi',
		userId: 'u',
		agentId: 'n8n',
		memoryType: undefined,
	});
	assert.equal(s.url, 'http://h:8000/memory/store');
	assert.deepEqual(s.body, { content: 'hi', user_id: 'u', agent_id: 'n8n' });
	const r = recallRequest('http://h:8000', {
		query: 'q',
		userId: '',
		agentId: 'n8n',
		limit: 5,
		mode: '',
		deep: false,
	});
	assert.deepEqual(r.body, { query: 'q', agent_id: 'n8n', limit: 5, keep_on_decline: true });
	const off = recallRequest('http://h:8000', { query: 'q', keepOnDecline: false });
	assert.equal(off.body.keep_on_decline, false);
});

test('a decline without memories says there is no record', () => {
	const out = simplifyRecall({ status: 'ABSTAINED', answer: null, memories: [], recall_id: 'r' });
	assert.equal(out.answered, false);
	assert.deepEqual(out.memories, []);
	assert.equal(out.message, NO_RECORD_MESSAGE);
	assert.equal(out.note, undefined);
});

test('a decline with memories keeps them, dated, with a not-sure message', () => {
	const out = simplifyRecall({
		status: 'ABSTAINED',
		answer: { text: 'x' },
		memories: [{ id: 1, content: 'I moved to Pune.', timestamp: 1709251200 }],
		recall_id: 'r',
	});
	assert.equal(out.answered, false);
	assert.equal(out.answer, null);
	assert.equal(out.message, NOT_SURE_MESSAGE);
	assert.equal(out.note, VALIDITY_NOTE);
	assert.equal(out.memories[0].content, 'I moved to Pune.');
	assert.equal(out.memories[0].date, '01 Mar 2024');
	const ok = simplifyRecall({ status: 'CONSISTENT', memories: [{ id: 1, content: 'y' }] });
	assert.equal(ok.answered, true);
	assert.equal(ok.message, undefined);
});

test('continueOnFail turns an error into an item', async () => {
	const failing = async () => {
		throw new Error('connection refused');
	};
	const { out } = await run(
		{
			operation: 'recall',
			query: 'q',
			userId: 'u',
			agentId: 'n8n',
			maxMemories: 5,
			mode: '',
			simplify: true,
			recallOptions: {},
		},
		{ url: 'http://127.0.0.1:1', apiKey: 'x' },
		{ transport: failing, continueOnFail: true },
	);
	assert.match(out[0].json.error, /connection refused/);
});

test(
	'live: credential test request, store, recall, decline',
	{ skip: !(URL_ && KEY) && 'set RECALLIC_URL and RECALLIC_SERVICE_KEY' },
	async () => {
		const credentials = { url: URL_, apiKey: KEY };
		const userId = `n8n-test-${Date.now()}`;

		// the credential's `test` request, with the real key and with a wrong one
		const t = new RecallicApi().test.request;
		const base = URL_.replace(/\/+$/, '');
		assert.equal((await fetch(base + t.url, { headers: authHeaders(credentials) })).status, 200);
		assert.equal(
			(await fetch(base + t.url, { headers: authHeaders({ apiKey: 'wrong' }) })).status,
			403,
		);

		const stored = await run(
			{
				operation: 'store',
				content: 'I moved to Lisbon last spring.',
				userId,
				agentId: 'n8n',
				simplify: true,
				options: {},
			},
			credentials,
		);
		assert.equal(stored.out[0].json.status, 'stored');
		assert.equal(typeof stored.out[0].json.memoryId, 'number');
		assert.deepEqual(stored.out[0].pairedItem, { item: 0 });

		const recallParams = (query) => ({
			operation: 'recall',
			query,
			userId,
			agentId: 'n8n',
			maxMemories: 3,
			mode: '',
			simplify: true,
			recallOptions: {},
		});
		const hit = await run(recallParams('Which city did I move to?'), credentials);
		assert.equal(hit.out[0].json.answered, true);
		assert.equal(hit.out[0].json.answer, 'Lisbon');
		assert.match(hit.out[0].json.memories[0].content, /Lisbon/);

		const miss = await run(recallParams("What is my dog's name?"), credentials);
		assert.equal(miss.out[0].json.answered, false);
		assert.equal(
			miss.out[0].json.message,
			miss.out[0].json.memories.length ? NOT_SURE_MESSAGE : NO_RECORD_MESSAGE,
		);
		const strict = await run(
			{ ...recallParams("What is my dog's name?"), recallOptions: { keepOnDecline: false } },
			credentials,
		);
		assert.equal(strict.requests[0].body.keep_on_decline, false);
		assert.deepEqual(strict.out[0].json.memories, []);
		assert.equal(strict.out[0].json.message, NO_RECORD_MESSAGE);

		// another user sees nothing of this user's memory
		const other = await run(
			{ ...recallParams('Which city did I move to?'), userId: `${userId}-other` },
			credentials,
		);
		assert.equal(other.out[0].json.answered, false);

		// raw output and the cautious mode reach the server
		const raw = await run(
			{ ...recallParams('Which city did I move to?'), simplify: false, mode: 'cautious' },
			credentials,
		);
		assert.equal(raw.requests[0].body.mode, 'cautious');
		assert.ok('receipt' in raw.out[0].json);
	},
);
