import type {
	IAuthenticateGeneric,
	Icon,
	ICredentialTestRequest,
	ICredentialType,
	INodeProperties,
} from 'n8n-workflow';

export class RecallicApi implements ICredentialType {
	name = 'recallicApi';

	displayName = 'Recallic API';

	icon: Icon = { light: 'file:../icons/recallic.svg', dark: 'file:../icons/recallic.dark.svg' };

	documentationUrl = 'https://github.com/Recallic/Recallic/tree/main/integrations/n8n#credentials';

	properties: INodeProperties[] = [
		{
			displayName: 'URL',
			name: 'url',
			type: 'string',
			default: 'http://localhost:8000',
			placeholder: 'https://recallic.example.com',
			description: 'Where your Recallic server runs',
			required: true,
		},
		{
			displayName: 'API Key',
			name: 'apiKey',
			type: 'string',
			typeOptions: { password: true },
			default: '',
			description:
				'A Recallic key. A key with role "service" can act for each of your users (set User ID on the node); a user\'s own key acts only for that user.',
			required: true,
		},
	];

	authenticate: IAuthenticateGeneric = {
		type: 'generic',
		properties: {
			headers: {
				'X-API-Key': '={{$credentials.apiKey}}',
			},
		},
	};

	test: ICredentialTestRequest = {
		request: {
			baseURL: '={{$credentials.url.replace(/\\/+$/, "")}}',
			url: '/memory/stats',
			method: 'GET',
			disableFollowRedirect: true,
		},
	};
}
