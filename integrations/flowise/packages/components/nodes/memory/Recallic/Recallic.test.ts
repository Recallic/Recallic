// Unit tests run with a mocked secureFetch. With RECALLIC_URL and RECALLIC_SERVICE_KEY set (and HTTP_SECURITY_CHECK=false
// when Recallic is on localhost), the live tests go through Flowise's real secureFetch to a running Recallic server.
const LIVE_URL = process.env.RECALLIC_URL
const LIVE_KEY = process.env.RECALLIC_SERVICE_KEY

const mockSecureFetch = jest.fn()
let mockApiKey = 'rx_test'
jest.mock('../../../src/httpSecurity', () => {
    const actual = jest.requireActual('../../../src/httpSecurity')
    return { ...actual, secureFetch: (...args: any[]) => mockSecureFetch(...args) }
})

jest.mock('../../../src/utils', () => ({
    getBaseClasses: jest.fn(() => ['RecallicMemoryExtended', 'BaseMemory']),
    getCredentialData: jest.fn(async () => ({ apiKey: mockApiKey })),
    getCredentialParam: jest.fn((name: string, data: any) => data[name]),
    mapChatMessageToBaseMessage: jest.fn(async (messages: any[]) => messages.map((m) => ({ role: m.role, content: m.content })))
}))

const { nodeClass: Recallic_Memory } = require('./Recallic')

const chatRows: any[] = []
const repository = { find: jest.fn(async () => [...chatRows].reverse()), delete: jest.fn(async () => ({})) }
const options = {
    appDataSource: { getRepository: () => repository },
    databaseEntities: { ChatMessage: 'ChatMessage' },
    chatflowid: 'flow-1',
    orgId: 'org-1'
}

const init = (inputs: Record<string, any>, input = '', baseURL = 'http://recallic.test:8000') =>
    new Recallic_Memory().init({ inputs: { baseURL, ...inputs }, credential: 'cred-1' }, input, options)

const reply = (data: any, status = 200) => ({
    ok: status < 300,
    status,
    json: async () => ({ status: 'success', data }),
    text: async () => ''
})

describe('Recallic memory node', () => {
    beforeEach(() => {
        mockApiKey = 'rx_test'
        mockSecureFetch.mockReset()
        chatRows.length = 0
    })

    it('needs a user ID unless the Flowise chat ID is used', async () => {
        await expect(init({ userId: '' })).rejects.toThrow(/User ID/)
        await expect(init({ useFlowiseChatId: true })).resolves.toBeDefined()
    })

    it('recalls for the latest message and gives the model the memories that answer it', async () => {
        mockSecureFetch.mockResolvedValueOnce(
            reply({
                status: 'CONSISTENT',
                answer: { text: 'Lisbon' },
                memories: [{ id: 7, content: 'I moved to Lisbon last spring.', timestamp: 1767225600 }]
            })
        )
        chatRows.push({ role: 'userMessage', content: 'hi' }, { role: 'apiMessage', content: 'hello' })
        const memory = await init({ userId: 'alice', mode: 'cautious', limit: 3 }, 'Which city did I move to?')
        const messages = await memory.getChatMessages('session-1', true)

        const [url, request] = mockSecureFetch.mock.calls[0]
        expect(url).toBe('http://recallic.test:8000/memory/recall')
        expect(request.headers['X-API-Key']).toBe('rx_test')
        expect(JSON.parse(request.body)).toEqual({
            query: 'Which city did I move to?',
            user_id: 'alice',
            agent_id: 'flowise',
            limit: 3,
            mode: 'cautious',
            keep_on_decline: true
        })
        expect(messages[0].content).toContain('(2026-01-01) I moved to Lisbon last spring.')
        expect(messages[0].content).toContain('A fact stays true until a later memory changes it.')
        expect(messages[0].content).not.toContain('Recallic is not sure')
        expect(messages.slice(1).map((m: any) => m.content)).toEqual(['hi', 'hello'])
    })

    it('on a decline with memories, gives them with a not-sure note', async () => {
        mockSecureFetch.mockResolvedValueOnce(
            reply({ status: 'ABSTAINED', answer: null, memories: [{ id: 1, content: 'I have a cat.', timestamp: 1767225600 }] })
        )
        const memory = await init({ userId: 'alice' }, "What is my dog's name?")
        const messages = await memory.getChatMessages('session-1', true)
        expect(messages[0].content).toContain('(2026-01-01) I have a cat.')
        expect(messages[0].content).toMatch(/Recallic is not sure these answer the message.*rather than guess\.$/)
        expect(messages[0].content).not.toMatch(/no stored memory answers/)
    })

    it('says there is no record when a decline brings no memories (or keepOnDecline is off)', async () => {
        mockSecureFetch.mockResolvedValueOnce(reply({ status: 'ABSTAINED', answer: null, memories: [] }))
        const memory = await init({ userId: 'alice', keepOnDecline: false }, "What is my dog's name?")
        const messages = await memory.getChatMessages('session-1', true)
        expect(JSON.parse(mockSecureFetch.mock.calls[0][1].body).keep_on_decline).toBe(false)
        expect(messages[0].content).toMatch(/no stored memory answers/)

        mockSecureFetch.mockResolvedValueOnce(reply({ status: 'NO_MATCH', memories: [] }))
        const quiet = await init({ userId: 'alice', tellModelOnDecline: false }, 'Anything?')
        expect(await quiet.getChatMessages('session-1', true)).toEqual([])
    })

    it('stores only what the user said, and nothing in search-only mode', async () => {
        mockSecureFetch.mockResolvedValue(reply({ status: 'stored', memory_id: 1 }))
        const memory = await init({ useFlowiseChatId: true })
        await memory.addChatMessages(
            [
                { text: 'I moved to Lisbon.', type: 'userMessage' },
                { text: 'Nice!', type: 'apiMessage' }
            ],
            'session-9'
        )
        expect(mockSecureFetch).toHaveBeenCalledTimes(1)
        const [url, request] = mockSecureFetch.mock.calls[0]
        expect(url).toBe('http://recallic.test:8000/memory/store')
        expect(JSON.parse(request.body)).toEqual({ content: 'I moved to Lisbon.', user_id: 'session-9', agent_id: 'flowise' })

        const searchOnly = await init({ userId: 'alice', searchOnly: true })
        await searchOnly.addChatMessages([{ text: 'x', type: 'userMessage' }], 's')
        expect(mockSecureFetch).toHaveBeenCalledTimes(1)
    })

    it('reports a server error', async () => {
        mockSecureFetch.mockResolvedValueOnce({ ok: false, status: 403, text: async () => '{"detail":"forbidden"}' })
        const memory = await init({ userId: 'alice' }, 'Where do I live?')
        await expect(memory.getChatMessages('s', true)).rejects.toThrow(/403/)
    })

    const live = LIVE_URL && LIVE_KEY ? describe : describe.skip
    live('against a live Recallic server (real secureFetch)', () => {
        jest.setTimeout(180_000)
        beforeEach(() => {
            mockApiKey = LIVE_KEY as string
            const { secureFetch } = jest.requireActual('../../../src/httpSecurity')
            mockSecureFetch.mockImplementation(secureFetch)
        })

        it('stores, recalls, declines and keeps users apart', async () => {
            const userId = `flowise-test-${Date.now()}`
            const writer = await init({ userId }, '', LIVE_URL)
            await writer.addChatMessages(
                [
                    { text: 'I moved to Lisbon last spring.', type: 'userMessage' },
                    { text: 'Lovely city!', type: 'apiMessage' }
                ],
                'session-live'
            )

            const hit = await (await init({ userId }, 'Which city did I move to?', LIVE_URL)).getChatMessages('session-live', true)
            expect(hit[0].content).toContain('I moved to Lisbon last spring.')

            const miss = await (await init({ userId }, "What is my dog's name?", LIVE_URL)).getChatMessages('session-live', true)
            expect(miss[0].content).toMatch(/no stored memory answers|Recallic is not sure these answer/)
            const strict = await (
                await init({ userId, keepOnDecline: false }, "What is my dog's name?", LIVE_URL)
            ).getChatMessages('session-live', true)
            expect(strict[0].content).toMatch(/no stored memory answers/)

            const other = await (
                await init({ userId: `${userId}-other` }, 'Which city did I move to?', LIVE_URL)
            ).getChatMessages('session-live', true)
            expect(other[0].content).toMatch(/no stored memory answers/)
        })
    })
})
