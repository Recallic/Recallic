import type {
	IDataObject,
	IExecuteFunctions,
	INodeExecutionData,
	INodeType,
	INodeTypeDescription,
	JsonObject,
} from 'n8n-workflow';
import { NodeApiError, NodeConnectionTypes, NodeOperationError } from 'n8n-workflow';

import {
	recallRequest,
	simplifyRecall,
	simplifyStore,
	storeRequest,
	unwrap,
	type RecallMode,
} from './request';

export class Recallic implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'Recallic',
		name: 'recallic',
		icon: { light: 'file:../../icons/recallic.svg', dark: 'file:../../icons/recallic.dark.svg' },
		group: ['transform'],
		version: 1,
		subtitle: '={{$parameter["operation"]}}',
		description:
			'Store and recall long-term memory with a self-hosted Recallic server; says when it has no record',
		defaults: {
			name: 'Recallic',
		},
		usableAsTool: true,
		inputs: [NodeConnectionTypes.Main],
		outputs: [NodeConnectionTypes.Main],
		credentials: [
			{
				name: 'recallicApi',
				required: true,
			},
		],
		properties: [
			{
				displayName: 'Resource',
				name: 'resource',
				type: 'options',
				noDataExpression: true,
				options: [{ name: 'Memory', value: 'memory' }],
				default: 'memory',
			},
			{
				displayName: 'Operation',
				name: 'operation',
				type: 'options',
				noDataExpression: true,
				displayOptions: { show: { resource: ['memory'] } },
				options: [
					{
						name: 'Recall',
						value: 'recall',
						description: 'Find what the user said before that answers a question',
						action: 'Recall a memory',
					},
					{
						name: 'Store',
						value: 'store',
						description: "Store a message in the user's memory",
						action: 'Store a memory',
					},
				],
				default: 'recall',
			},
			{
				displayName: 'Query',
				name: 'query',
				type: 'string',
				required: true,
				default: '',
				placeholder: 'Which city did I move to?',
				description: "The question to answer from the user's memory",
				displayOptions: { show: { resource: ['memory'], operation: ['recall'] } },
			},
			{
				displayName: 'Content',
				name: 'content',
				type: 'string',
				typeOptions: { rows: 3 },
				required: true,
				default: '',
				placeholder: 'I moved to Lisbon last spring.',
				description: 'The message to remember, as the user said it',
				displayOptions: { show: { resource: ['memory'], operation: ['store'] } },
			},
			{
				displayName: 'User ID',
				name: 'userId',
				type: 'string',
				default: '',
				description:
					'Whose memory. Needed with a "service" key, which acts for each of your users; leave empty with a user\'s own key.',
				displayOptions: { show: { resource: ['memory'] } },
			},
			{
				displayName: 'Agent ID',
				name: 'agentId',
				type: 'string',
				default: 'n8n',
				description:
					"Recallic agent ID. An agent reads back its own private memories and any agent's shared ones.",
				displayOptions: { show: { resource: ['memory'] } },
			},
			{
				displayName: 'Max Memories',
				name: 'maxMemories',
				type: 'number',
				typeOptions: { minValue: 1, maxValue: 100 },
				default: 5,
				description: 'At most this many memories in the answer',
				displayOptions: { show: { resource: ['memory'], operation: ['recall'] } },
			},
			{
				displayName: 'Mode',
				name: 'mode',
				type: 'options',
				options: [
					{
						name: 'Balanced',
						value: 'balanced',
					},
					{
						name: 'Cautious',
						value: 'cautious',
						description: 'Stricter reader: declines more, fewer wrong answers to trick questions',
					},
					{
						name: 'Cautious Lite',
						value: 'cautious_lite',
						description: 'Cautious, plus one re-ranked second look before declining: fewer refusals (needs a Recallic server from Dec 2026)',
					},
					{
						name: 'Helpful',
						value: 'helpful',
						description: 'Answers more counting, ordering and "how long between" questions',
					},
					{
						name: 'Server Default',
						value: '',
						description: "Use the server's recall.mode setting",
					},
				],
				default: '',
				description: 'How readily Recallic answers',
				displayOptions: { show: { resource: ['memory'], operation: ['recall'] } },
			},
			{
				displayName: 'Simplify Output',
				name: 'simplify',
				type: 'boolean',
				default: true,
				description:
					'Whether to return only the essentials (answer, dated memories, and a "not sure" or "no record" message when Recallic declines) instead of the full response',
				displayOptions: { show: { resource: ['memory'] } },
			},
			{
				displayName: 'Options',
				name: 'options',
				type: 'collection',
				placeholder: 'Add Option',
				default: {},
				displayOptions: { show: { resource: ['memory'], operation: ['store'] } },
				options: [
					{
						displayName: 'Memory Type',
						name: 'memoryType',
						type: 'options',
						options: [
							{ name: 'Private', value: 'private', description: 'Only this agent reads it back' },
							{
								name: 'Shared',
								value: 'shared',
								description: 'Every agent of this user reads it back',
							},
						],
						default: 'private',
					},
				],
			},
			{
				displayName: 'Options',
				name: 'recallOptions',
				type: 'collection',
				placeholder: 'Add Option',
				default: {},
				displayOptions: { show: { resource: ['memory'], operation: ['recall'] } },
				options: [
					{
						displayName: 'Deep',
						name: 'deep',
						type: 'boolean',
						default: false,
						description:
							'Whether to re-read the candidates with a re-ranker: better when the answer is spread over several memories, slower',
					},
					{
						displayName: 'Keep Memories on Decline',
						name: 'keepOnDecline',
						type: 'boolean',
						default: true,
						description:
							'Whether to still return the memories when Recallic is not sure they answer, with a note saying so (off: only the "no record" message)',
					},
				],
			},
		],
	};

	async execute(this: IExecuteFunctions): Promise<INodeExecutionData[][]> {
		const items = this.getInputData();
		const returnData: INodeExecutionData[] = [];
		const credentials = await this.getCredentials('recallicApi');

		for (let i = 0; i < items.length; i++) {
			try {
				const operation = this.getNodeParameter('operation', i) as string;
				const userId = (this.getNodeParameter('userId', i, '') as string).trim();
				const agentId = (this.getNodeParameter('agentId', i, 'n8n') as string).trim();
				const simplify = this.getNodeParameter('simplify', i, true) as boolean;

				let json: IDataObject;
				if (operation === 'store') {
					const content = this.getNodeParameter('content', i) as string;
					if (!content.trim()) {
						throw new NodeOperationError(this.getNode(), 'Content is empty', { itemIndex: i });
					}
					const options = this.getNodeParameter('options', i, {}) as IDataObject;
					const request = storeRequest(credentials.url as string, {
						content,
						userId,
						agentId,
						memoryType: options.memoryType as 'private' | 'shared' | undefined,
					});
					const data = unwrap(
						await this.helpers.httpRequestWithAuthentication.call(this, 'recallicApi', request),
					);
					json = simplify ? simplifyStore(data) : data;
				} else if (operation === 'recall') {
					const query = this.getNodeParameter('query', i) as string;
					if (!query.trim()) {
						throw new NodeOperationError(this.getNode(), 'Query is empty', { itemIndex: i });
					}
					const recallOptions = this.getNodeParameter('recallOptions', i, {}) as IDataObject;
					const request = recallRequest(credentials.url as string, {
						query,
						userId,
						agentId,
						limit: this.getNodeParameter('maxMemories', i, 5) as number,
						mode: this.getNodeParameter('mode', i, '') as RecallMode,
						deep: recallOptions.deep === true,
						keepOnDecline: recallOptions.keepOnDecline !== false,
					});
					const data = unwrap(
						await this.helpers.httpRequestWithAuthentication.call(this, 'recallicApi', request),
					);
					json = simplify ? simplifyRecall(data) : data;
				} else {
					throw new NodeOperationError(this.getNode(), `Unknown operation: ${operation}`, {
						itemIndex: i,
					});
				}

				returnData.push({ json, pairedItem: { item: i } });
			} catch (error) {
				if (this.continueOnFail()) {
					returnData.push({
						json: { error: (error as Error).message },
						pairedItem: { item: i },
					});
					continue;
				}
				if (error instanceof NodeOperationError) {
					throw new NodeOperationError(this.getNode(), error, { itemIndex: i });
				}
				throw new NodeApiError(this.getNode(), error as JsonObject, { itemIndex: i });
			}
		}

		return [returnData];
	}
}
