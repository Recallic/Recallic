import { INodeParams, INodeCredential } from '../src/Interface'

class RecallicApi implements INodeCredential {
    label: string
    name: string
    version: number
    description: string
    inputs: INodeParams[]

    constructor() {
        this.label = 'Recallic API'
        this.name = 'recallicApi'
        this.version = 1.0
        this.description =
            'A key for your self-hosted <a target="_blank" href="https://www.recallic.com">Recallic</a> server. A key with role "service" acts for each of your users.'
        this.inputs = [
            {
                label: 'API Key',
                name: 'apiKey',
                type: 'password',
                description: 'Created on the Recallic server, e.g. python -m backend.tools.keys create --user my-flowise --role service'
            }
        ]
    }
}

module.exports = { credClass: RecallicApi }
