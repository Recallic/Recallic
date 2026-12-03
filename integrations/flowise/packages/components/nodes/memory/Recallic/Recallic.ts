import { BufferMemoryInput, InputValues, MemoryVariables, OutputValues } from '@langchain/classic/memory'
import { BaseMessage } from '@langchain/core/messages'
import { DataSource } from 'typeorm'
import {
    FlowiseMemory,
    ICommonObject,
    IDatabaseEntity,
    IMessage,
    INode,
    INodeData,
    INodeParams,
    MemoryMethods,
    MessageType
} from '../../../src/Interface'
import { getBaseClasses, getCredentialData, getCredentialParam, mapChatMessageToBaseMessage } from '../../../src/utils'
import { secureFetch } from '../../../src/httpSecurity'

const NO_RECORD =
    "Recallic memory: no stored memory answers the user's latest message. Do not guess or invent details about the user's past; if they ask, say you have no record of it."

const VALIDITY = '(Each memory is dated. A fact stays true until a later memory changes it.)'
const NOT_SURE =
    "Recallic is not sure these answer the message: if none of them does, say you don't have a record of it rather than guess."

type RecallMode = '' | 'cautious' | 'cautious_lite' | 'balanced' | 'helpful'

class Recallic_Memory implements INode {
    label: string
    name: string
    version: number
    description: string
    type: string
    icon: string
    category: string
    baseClasses: string[]
    credential: INodeParams
    inputs: INodeParams[]

    constructor() {
        this.label = 'Recallic'
        this.name = 'recallicMemory'
        this.version = 1.1
        this.type = 'RecallicMemory'
        this.icon = 'recallic.svg'
        this.category = 'Memory'
        this.description =
            'Long-term memory on a self-hosted Recallic server: recalls what the user said before, says when it has no record, no LLM calls for memory'
        this.baseClasses = [this.type, ...getBaseClasses(RecallicMemoryExtended)]
        this.credential = {
            label: 'Connect Credential',
            name: 'credential',
            type: 'credential',
            description: 'API key for your Recallic server',
            credentialNames: ['recallicApi']
        }
        this.inputs = [
            {
                label: 'Base URL',
                name: 'baseURL',
                type: 'string',
                default: 'http://127.0.0.1:8000',
                description:
                    'Where Recallic runs. Flowise blocks private and local addresses by default: set HTTP_DENY_LIST (or HTTP_SECURITY_CHECK=false) to reach a Recallic on your own network.'
            },
            {
                label: 'User ID',
                name: 'userId',
                type: 'string',
                description: 'Whose memory. Required unless "Use Flowise Chat ID" is on. Can be set per request with overrideConfig.',
                default: '',
                optional: true
            },
            {
                label: 'Use Flowise Chat ID',
                name: 'useFlowiseChatId',
                type: 'boolean',
                description: 'Use the Flowise chat (session) ID as the Recallic user ID, instead of the User ID above',
                default: false,
                optional: true
            },
            {
                label: 'Agent ID',
                name: 'agentId',
                type: 'string',
                description: "Recallic agent ID. An agent reads back its own private memories and any agent's shared ones.",
                default: 'flowise',
                optional: true,
                additionalParams: true
            },
            {
                label: 'Max Memories',
                name: 'limit',
                type: 'number',
                description: 'At most this many memories given to the model',
                default: 5,
                optional: true,
                additionalParams: true
            },
            {
                label: 'Mode',
                name: 'mode',
                type: 'options',
                description: 'How readily Recallic answers',
                options: [
                    { label: 'Server Default', name: '', description: "The server's recall.mode setting" },
                    { label: 'Cautious', name: 'cautious', description: 'Declines more; fewer wrong answers to trick questions' },
                    { label: 'Cautious Lite', name: 'cautious_lite', description: 'Cautious, plus one re-ranked second look before declining: fewer refusals (needs a Recallic server from Dec 2026)' },
                    { label: 'Balanced', name: 'balanced' },
                    { label: 'Helpful', name: 'helpful', description: 'Answers more counting, ordering and "how long between" questions' }
                ],
                default: '',
                optional: true,
                additionalParams: true
            },
            {
                label: 'Keep Memories On Decline',
                name: 'keepOnDecline',
                type: 'boolean',
                description:
                    'When Recallic is not sure its memories answer the message, still give them to the model with a note saying so (off: give nothing)',
                default: true,
                optional: true,
                additionalParams: true
            },
            {
                label: 'Tell Model On Decline',
                name: 'tellModelOnDecline',
                type: 'boolean',
                description: 'When no stored memory comes back for the message, tell the model so instead of giving it nothing',
                default: true,
                optional: true,
                additionalParams: true
            },
            {
                label: 'Search Only',
                name: 'searchOnly',
                type: 'boolean',
                description: "Recall only; do not store the user's messages",
                default: false,
                optional: true,
                additionalParams: true
            },
            {
                label: 'Recent Messages',
                name: 'windowSize',
                type: 'number',
                description: 'How many recent messages of this chat to keep in the conversation, besides the recalled memories',
                default: 10,
                optional: true,
                additionalParams: true
            },
            {
                label: 'Memory Key',
                name: 'memoryKey',
                type: 'string',
                default: 'chat_history',
                additionalParams: true
            }
        ]
    }

    async init(nodeData: INodeData, input: string, options: ICommonObject): Promise<any> {
        const userId = ((nodeData.inputs?.userId as string) || '').trim()
        const useFlowiseChatId = (nodeData.inputs?.useFlowiseChatId as boolean) || false
        if (!useFlowiseChatId && !userId) {
            throw new Error('Recallic: User ID cannot be empty when "Use Flowise Chat ID" is off.')
        }

        const credentialData = await getCredentialData(nodeData.credential ?? '', options)
        const apiKey = getCredentialParam('apiKey', credentialData, nodeData)
        const limit = parseInt(String(nodeData.inputs?.limit ?? ''), 10)
        const windowSize = parseInt(String(nodeData.inputs?.windowSize ?? ''), 10)

        return new RecallicMemoryExtended({
            baseURL: (nodeData.inputs?.baseURL as string) || 'http://127.0.0.1:8000',
            apiKey,
            userId,
            useFlowiseChatId,
            agentId: ((nodeData.inputs?.agentId as string) || 'flowise').trim(),
            limit: Number.isFinite(limit) && limit > 0 ? limit : 5,
            mode: ((nodeData.inputs?.mode as string) || '') as RecallMode,
            keepOnDecline: nodeData.inputs?.keepOnDecline !== false,
            tellModelOnDecline: nodeData.inputs?.tellModelOnDecline !== false,
            searchOnly: (nodeData.inputs?.searchOnly as boolean) || false,
            windowSize: Number.isFinite(windowSize) && windowSize >= 0 ? windowSize : 10,
            memoryKey: (nodeData.inputs?.memoryKey as string) || 'chat_history',
            input,
            appDataSource: options.appDataSource as DataSource,
            databaseEntities: options.databaseEntities as IDatabaseEntity,
            chatflowid: options.chatflowid as string,
            orgId: options.orgId as string
        })
    }
}

interface RecallicMemoryInput {
    baseURL: string
    apiKey: string
    userId: string
    useFlowiseChatId: boolean
    agentId: string
    limit: number
    mode: RecallMode
    keepOnDecline: boolean
    tellModelOnDecline: boolean
    searchOnly: boolean
    windowSize: number
    input: string
    appDataSource: DataSource
    databaseEntities: IDatabaseEntity
    chatflowid: string
    orgId: string
}

class RecallicMemoryExtended extends FlowiseMemory implements MemoryMethods {
    baseURL: string
    apiKey: string
    userId: string
    useFlowiseChatId: boolean
    agentId: string
    limit: number
    mode: RecallMode
    keepOnDecline: boolean
    tellModelOnDecline: boolean
    searchOnly: boolean
    windowSize: number
    input: string
    appDataSource: DataSource
    databaseEntities: IDatabaseEntity
    chatflowid: string
    orgId: string

    constructor(fields: BufferMemoryInput & RecallicMemoryInput) {
        super(fields)
        this.baseURL = fields.baseURL.trim().replace(/\/+$/, '')
        this.apiKey = fields.apiKey
        this.userId = fields.userId
        this.useFlowiseChatId = fields.useFlowiseChatId
        this.agentId = fields.agentId
        this.limit = fields.limit
        this.mode = fields.mode
        this.keepOnDecline = fields.keepOnDecline !== false
        this.tellModelOnDecline = fields.tellModelOnDecline
        this.searchOnly = fields.searchOnly
        this.windowSize = fields.windowSize
        this.input = fields.input
        this.appDataSource = fields.appDataSource
        this.databaseEntities = fields.databaseEntities
        this.chatflowid = fields.chatflowid
        this.orgId = fields.orgId
    }

    private effectiveUserId(sessionId = ''): string {
        const id = this.useFlowiseChatId ? sessionId : this.userId
        if (!id) throw new Error('Recallic: no user ID. Set "User ID", or turn on "Use Flowise Chat ID" and chat with a session.')
        return id
    }

    private async request(path: string, body: ICommonObject): Promise<ICommonObject> {
        // maxRedirects 0: secureFetch follows redirects itself and keeps the headers, which would send X-API-Key to
        // whatever host a redirect names. A redirect is reported instead.
        let res: Awaited<ReturnType<typeof secureFetch>>
        try {
            res = await secureFetch(
                `${this.baseURL}${path}`,
                {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-API-Key': this.apiKey },
                    body: JSON.stringify(body)
                },
                0
            )
        } catch (e) {
            if (e instanceof Error && e.message === 'Too many redirects') {
                throw new Error(
                    'Recallic: the server redirected; redirects are not followed, so the API key is only sent to the configured URL. ' +
                        'Set the Recallic URL to the final address (for example https:// instead of http://).'
                )
            }
            throw e
        }
        if (!res.ok) {
            throw new Error(`Recallic ${path} returned ${res.status}: ${(await res.text()).slice(0, 300)}`)
        }
        const json = (await res.json()) as ICommonObject
        return (json.data ?? json) as ICommonObject
    }

    /**
     * What to give the model for this message: the dated memories (with a "not sure" note when Recallic declined but
     * kept them, keep_on_decline), a plain "no record" when none came back, or nothing.
     */
    async recallContext(query: string, sessionId = ''): Promise<string> {
        if (!query?.trim()) return ''
        const body: ICommonObject = {
            query,
            user_id: this.effectiveUserId(sessionId),
            agent_id: this.agentId,
            limit: this.limit,
            keep_on_decline: this.keepOnDecline
        }
        if (this.mode) body.mode = this.mode
        const data = await this.request('/memory/recall', body)
        if (!Array.isArray(data.memories) || !data.memories.length) {
            return this.tellModelOnDecline ? NO_RECORD : ''
        }
        const lines = (data.memories as ICommonObject[]).map((m) => {
            const when = typeof m.timestamp === 'number' ? new Date(m.timestamp * 1000).toISOString().slice(0, 10) : ''
            return `- ${when ? `(${when}) ` : ''}${m.content_resolved ?? m.content}`
        })
        const out = [
            'Recallic memory: what this user said before that bears on their latest message, most relevant first:',
            VALIDITY,
            ...lines
        ]
        // Only CONSISTENT is an answer; on ABSTAINED / NO_MATCH Recallic declined, so the model is told it is not sure.
        if (data.status !== 'CONSISTENT') out.push(NOT_SURE)
        return out.join('\n')
    }

    async storeMessage(content: string, sessionId = ''): Promise<void> {
        if (this.searchOnly || !content?.trim()) return
        await this.request('/memory/store', { content, user_id: this.effectiveUserId(sessionId), agent_id: this.agentId })
    }

    async loadMemoryVariables(values: InputValues, overrideSessionId = ''): Promise<MemoryVariables> {
        const query = (values[this.inputKey ?? 'input'] as string) ?? this.input
        return { [this.memoryKey]: await this.recallContext(query, overrideSessionId) }
    }

    async saveContext(inputValues: InputValues, _outputValues: OutputValues, overrideSessionId = ''): Promise<void> {
        await this.storeMessage(inputValues[this.inputKey ?? 'input'] as string, overrideSessionId)
    }

    async getChatMessages(
        overrideSessionId = '',
        returnBaseMessages = false,
        prependMessages?: IMessage[]
    ): Promise<IMessage[] | BaseMessage[]> {
        let chatMessage: any[] = []
        if (overrideSessionId && this.windowSize > 0) {
            chatMessage = await this.appDataSource.getRepository(this.databaseEntities['ChatMessage']).find({
                where: { sessionId: overrideSessionId, chatflowid: this.chatflowid },
                order: { createdDate: 'DESC' },
                take: this.windowSize
            })
            chatMessage = chatMessage.reverse()
        }
        if (prependMessages?.length) {
            chatMessage.unshift(...prependMessages.map((m) => ({ ...m, role: m.role ?? m.type, content: m.content ?? m.message })))
        }

        if (!returnBaseMessages) {
            return chatMessage.map((m) => ({ message: m.content as string, type: m.role as MessageType }))
        }

        const context = await this.recallContext(this.input, overrideSessionId)
        // Flowise chat history holds only user and AI messages (as other memory nodes do, the context goes in as an AI message)
        if (context) chatMessage.unshift({ role: 'apiMessage', content: context })
        return await mapChatMessageToBaseMessage(chatMessage, this.orgId)
    }

    async addChatMessages(msgArray: { text: string; type: MessageType }[], overrideSessionId = ''): Promise<void> {
        // Recallic keeps what the user said; the assistant's replies are already in the Flowise chat history.
        for (const msg of msgArray) {
            if (msg.type === 'userMessage') await this.storeMessage(msg.text, overrideSessionId)
        }
    }

    async clearChatMessages(overrideSessionId = ''): Promise<void> {
        // Clears this chat's messages in Flowise. Long-term memories stay in Recallic; delete them there (with receipts).
        if (!overrideSessionId) return
        await this.appDataSource
            .getRepository(this.databaseEntities['ChatMessage'])
            .delete({ sessionId: overrideSessionId, chatflowid: this.chatflowid })
    }
}

module.exports = { nodeClass: Recallic_Memory }
