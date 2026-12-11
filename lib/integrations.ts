/* The integration pages (/integrations/<slug>). Each entry mirrors integrations/<dir>/README.md (or, for MCP,
   docs/quickstart.md section 8): keep them in step when an integration changes. */

export type Integration = {
    slug: string;
    name: string;            // the framework or app, as people search for it
    title: string;           // page <h1> and <title>
    description: string;     // meta description: what someone searching would want to know
    lede: string;
    packageName: string;     // what to install
    install: string;
    codeLabel: string;
    code: string;
    points: string[];
    settings: [string, string, string][];   // option, default, what it does
    readme: string;          // path in the repo
    registry?: { label: string; href: string };
    comingFrom?: string;     // one line for people who searched for a competitor's integration; links to /compare
};

const REPO = "https://github.com/Recallic/Recallic/blob/main";

export const INTEGRATIONS: Integration[] = [
    {
        slug: "open-webui",
        name: "Open WebUI",
        title: "Long-term memory plugin for Open WebUI",
        description: "Self-hosted long-term memory plugin for Open WebUI, an alternative to Mem0: recalls what each user said before, says when there is no record, no LLM calls.",
        comingFrom: "Coming from Mem0? Mem0 asks an LLM to extract memories from every message; Recallic stores what the user said with no LLM calls, and tells the model when there is no record.",
        lede: "One filter, no code. Every chat remembers what each user told any model before, and when nothing answers, the model is told there is no record instead of guessing.",
        packageName: "recallic_memory_filter.py",
        install: "Admin Panel → Functions → Import from URL",
        codeLabel: "Setup",
        code: `# 1. On the Recallic server: one key that acts for every Open WebUI user
python -m backend.tools.keys create --user open-webui --role service

# 2. Open WebUI → Admin Panel → Functions → Import from URL:
https://github.com/Recallic/Recallic/blob/main/integrations/open-webui/recallic_memory_filter.py

# 3. Valves (gear icon): recallic_url, api_key  →  toggle Active, then Global`,
        points: [
            "Recalls what this user said in earlier chats, with any model, and gives it to the model as a short note; the memories appear as sources under the reply.",
            "When nothing answers, the model is told there is no record, so it does not invent the user's past.",
            "Stores each new message after recalling, so a question never recalls itself.",
            "Each user's memories stay apart; if Recallic is down, the chat carries on without memory.",
        ],
        settings: [
            ["mode", "balanced", "cautious reads with a stricter reader and declines more; helpful answers more counting, ordering and time questions"],
            ["limit", "5", "memories given to the model per turn"],
            ["store_assistant_replies", "off", "also store the model's replies (off: memories are what the user said)"],
            ["tell_model_on_decline", "on", "when nothing answers, tell the model not to guess"],
        ],
        readme: `${REPO}/integrations/open-webui/README.md`,
    },
    {
        slug: "llama-index",
        name: "LlamaIndex",
        title: "Long-term memory for LlamaIndex agents",
        description: "RecallicMemoryBlock plugs a self-hosted Recallic server into LlamaIndex's Memory: agents recall what each user said in earlier sessions and decline honestly when nothing answers. No LLM calls for memory.",
        lede: "A memory block for LlamaIndex's Memory. Each turn it recalls what this user said in any earlier session, and stores new messages right away.",
        packageName: "llama-index-memory-recallic",
        install: "pip install llama-index-memory-recallic",
        codeLabel: "Python",
        code: `import os
from llama_index.core.agent.workflow import FunctionAgent
from llama_index.core.memory import Memory
from llama_index.memory.recallic import RecallicMemoryBlock

block = RecallicMemoryBlock(api_key=os.environ["RECALLIC_SERVICE_KEY"],
                            base_url="http://localhost:8000", user_id="alice")
memory = Memory.from_defaults(session_id="alice-chat-1", memory_blocks=[block])

agent = FunctionAgent(llm=llm, tools=[...])
await agent.run("I moved to Pune in March.", memory=memory)

# days later, a new session with the same user
later = Memory.from_defaults(session_id="alice-chat-2", memory_blocks=[block])
await agent.run("Which city did I move to?", memory=later)   # "You moved to Pune."`,
        points: [
            "Recalls on the user's latest message, across sessions and agents, and adds it to the agent's context.",
            "When nothing answers, the agent is told there is no record instead of being handed near-misses.",
            "Stores new user messages every turn, not only when they fall out of short-term memory.",
            "Tested with a real LlamaIndex chat engine: a new session answered from memory and declined a question never asked.",
        ],
        settings: [
            ["user_id", "none", "whose memory this is (needed with a service key)"],
            ["mode", "server's", "cautious, balanced or helpful"],
            ["store_immediately", "True", "store each turn; False stores only what LlamaIndex moves out of short-term memory"],
            ["tell_model_on_decline", "True", "when nothing answers, tell the model not to guess"],
        ],
        readme: `${REPO}/integrations/llama-index/README.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/llama-index-memory-recallic/" },
    },
    {
        slug: "vercel-ai-sdk",
        name: "Vercel AI SDK",
        title: "Memory for the Vercel AI SDK",
        description: "recallicMemory() is AI SDK middleware that gives any model a self-hosted memory: it recalls what each user said before, declines honestly when nothing answers, and works with generateText, streamText and tools.",
        lede: "Wrap any model once. Before each call it recalls what this user said before; one wrapped model serves every user of your app.",
        packageName: "recallic-ai-sdk",
        install: "npm install recallic-ai-sdk ai",
        codeLabel: "TypeScript",
        code: `import { generateText, wrapLanguageModel } from "ai";
import { openai } from "@ai-sdk/openai";
import { recallicMemory } from "recallic-ai-sdk";

const model = wrapLanguageModel({
    model: openai("gpt-4.1-mini"),
    middleware: recallicMemory({ apiKey: process.env.RECALLIC_SERVICE_KEY!, baseUrl: "http://localhost:8000" }),
});

const { text } = await generateText({
    model,
    prompt: "Which city did I move to?",
    providerOptions: { recallic: { userId: "alice" } },   // whose memory, per call
});`,
        points: [
            "Memories go in as a system message after your own system prompt; when nothing answers, the model is told there is no record.",
            "Works with generateText, streamText, tools and multi-step calls: a tool loop recalls once and stores once.",
            "If Recallic is unreachable, the call goes on without memory instead of failing.",
            "AI SDK 7 by default, AI SDK 6 with specificationVersion: \"v3\".",
        ],
        settings: [
            ["userId", "per call", "whose memory, fixed here or with providerOptions.recallic.userId"],
            ["mode", "server's", "cautious, balanced or helpful"],
            ["limit", "5", "memories given to the model"],
            ["tellModelOnDecline", "true", "when nothing answers, tell the model not to guess"],
        ],
        readme: `${REPO}/integrations/vercel-ai/README.md`,
        registry: { label: "npm", href: "https://www.npmjs.com/package/recallic-ai-sdk" },
    },
    {
        slug: "haystack",
        name: "Haystack",
        title: "Long-term memory for Haystack agents",
        description: "recallic_tools gives Haystack's Agent (2.x and 3.x) recall_memory and save_memory tools over your own Recallic server; RecallicMemoryStore follows the MemoryStore protocol. Searches say when there is no record. No LLM calls for memory.",
        lede: "Memory tools for Haystack's Agent, per user from each run, or a MemoryStore for the experimental Agent. Backed by your own Recallic server.",
        packageName: "recallic-haystack",
        install: "pip install recallic-haystack",
        codeLabel: "Python",
        code: `from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from recallic_haystack import RecallicMemoryStore, recallic_tools

store = RecallicMemoryStore(base_url="http://localhost:8000")   # key from RECALLIC_API_KEY
agent = Agent(chat_generator=OpenAIChatGenerator(), tools=recallic_tools(store),
              system_prompt="Use recall_memory for anything the user told you before; save_memory for new facts.",
              state_schema={"user_id": {"type": str}})

agent.run(messages=[ChatMessage.from_user("I moved to Pune in March.")], user_id="alice")
agent.run(messages=[ChatMessage.from_user("Where did I move?")], user_id="alice")`,
        points: [
            "recallic_tools: recall_memory and save_memory for Haystack's core Agent; the user comes from each run's state.",
            "When nothing answers, recall_memory says there is no record instead of passing near-misses.",
            "RecallicMemoryStore follows haystack-experimental's MemoryStore protocol, where the Mem0 store goes.",
            "Tested with real Agent runs on haystack-ai 3.5 and 2.23.",
        ],
        settings: [
            ["agent_id", "haystack", "Recallic agent id; each agent reads back what it wrote"],
            ["mode", "server's", "cautious, balanced or helpful"],
            ["user_id", "from the run", "recallic_tools(store, user_id=...) fixes it instead"],
        ],
        readme: `${REPO}/integrations/haystack/README.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/recallic-haystack/" },
    },
    {
        slug: "langchain",
        name: "LangChain & LangGraph",
        title: "Long-term memory for LangChain and LangGraph agents",
        description: "langchain-recallic gives LangChain and LangGraph agents self-hosted long-term memory: middleware for create_agent, a retriever and memory tools. It says when it has no record. No LLM calls for memory.",
        lede: "Add one middleware to create_agent: each turn recalls what this user said before, in any thread, or tells the model there is no record.",
        packageName: "langchain-recallic",
        install: "pip install langchain-recallic",
        codeLabel: "Python",
        code: `import os
from langchain.agents import create_agent
from langchain_recallic import RecallicMiddleware

memory = RecallicMiddleware(os.environ["RECALLIC_SERVICE_KEY"],
                            base_url="http://localhost:8000")
agent = create_agent("openai:gpt-5-mini", tools=[...], middleware=[memory])

alice = {"configurable": {"user_id": "alice"}}
agent.invoke({"messages": [{"role": "user", "content": "I moved to Pune in March."}]}, config=alice)
# another thread, days later
agent.invoke({"messages": [{"role": "user", "content": "Which city do I live in now?"}]}, config=alice)`,
        points: [
            "RecallicMiddleware recalls on the user's latest message before the model answers and keeps your own system prompt.",
            "When nothing answers, the model is told there is no record instead of being handed near-misses.",
            "RecallicRetriever for chains and your own LangGraph nodes; recallic_tools() when the agent should decide itself.",
            "Each user's memory is separate: user_id is fixed, or read per run from the context or config.",
        ],
        settings: [
            ["user_id", "None", "fixed user; None reads user_id from the run's context or configurable"],
            ["mode", "server's", "cautious, balanced or helpful"],
            ["limit", "5", "memories given to the model per turn"],
        ],
        readme: `${REPO}/integrations/langchain/README.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/langchain-recallic/" },
    },
    {
        slug: "google-adk",
        name: "Google ADK",
        title: "A memory service for Google ADK agents",
        description: "RecallicMemoryService is a self-hosted memory service for Google's Agent Development Kit: sessions are stored with their real dates and searches return nothing when nothing answers. No LLM calls for memory.",
        lede: "Plug Recallic into an ADK Runner as its memory service. Sessions go in with their real dates; load_memory gets back only what answers.",
        packageName: "recallic-adk",
        install: "pip install recallic-adk",
        codeLabel: "Python",
        code: `import os
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import load_memory
from recallic_adk import RecallicMemoryService

memory = RecallicMemoryService(api_key=os.environ["RECALLIC_SERVICE_KEY"],
                               base_url="http://localhost:8000")
agent = Agent(name="assistant", model="gemini-2.5-flash", instruction="...", tools=[load_memory])
runner = Runner(agent=agent, app_name="my_app", session_service=InMemorySessionService(),
                memory_service=memory)

# after a conversation:
await memory.add_session_to_memory(session)`,
        points: [
            "Maps ADK's user_id to the Recallic user and app_name to the agent, so each app reads back what it wrote.",
            "Each event is stored with the time it happened, even when ADK hands the session over later.",
            "When nothing answers, search_memory returns no memories, so the agent is not handed near-misses.",
            "Storing a session again stores nothing twice; sessions go in one request per 100 events.",
        ],
        settings: [
            ["mode", "server's", "cautious, balanced or helpful"],
            ["limit", "10", "memories per search"],
            ["store_authors", "(\"user\",)", "which event authors are stored; None stores every author"],
        ],
        readme: `${REPO}/integrations/google-adk/README.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/recallic-adk/" },
    },
    {
        slug: "agent-framework",
        name: "Microsoft Agent Framework",
        title: "Long-term memory for Microsoft Agent Framework agents",
        description: "RecallicContextProvider gives Microsoft Agent Framework agents long-term memory from your own Recallic server: it recalls what each user said before every run, says when there is no record, and needs no LLM calls for memory.",
        lede: "A context provider. Before each run it recalls what this user said before and adds it to the agent's instructions; after the run it stores what they said.",
        packageName: "agent-framework-recallic",
        install: "pip install agent-framework-recallic",
        codeLabel: "Python",
        code: `import os
from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient
from agent_framework_recallic import RecallicContextProvider

memory = RecallicContextProvider(os.environ["RECALLIC_SERVICE_KEY"], base_url="http://localhost:8000")
agent = Agent(client=OpenAIChatClient(), instructions="You are a helpful assistant.",
              context_providers=[memory])

session = agent.create_session()
session.state["user_id"] = "alice"
await agent.run("I moved to Pune in March.", session=session)

later = agent.create_session()                     # days later, a new session
later.state["user_id"] = "alice"
await agent.run("Which city did I move to?", session=later)   # "Pune."`,
        points: [
            "Recalls on the user's latest message before each run and adds the memories to the instructions; your own instructions are kept.",
            "When nothing answers, the model is told there is no record instead of being handed near-misses.",
            "Stores the user's messages after the run (not the model's replies). The user comes from the session state, the run, or a fixed id.",
            "Optional recall_memory and save_memory tools. Tested with a real Agent run on agent-framework-core 1.26.",
        ],
        settings: [
            ["user_id", "None", "the user when the session and run name none"],
            ["agent_id", "agent-framework", "Recallic agent id; each agent reads back what it wrote"],
            ["mode", "server's", "cautious, balanced or helpful"],
            ["limit", "5", "memories given to the model per run"],
            ["add_tools", "False", "also give the model recall_memory and save_memory tools"],
        ],
        readme: `${REPO}/integrations/agent-framework/README.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/agent-framework-recallic/" },
    },
    {
        slug: "pydantic-ai",
        name: "Pydantic AI",
        title: "Long-term memory for Pydantic AI agents",
        description: "RecallicMemory is a Pydantic AI capability that gives agents long-term memory from your own Recallic server: it recalls what each user said before, says when there is no record, and needs no LLM calls for memory.",
        lede: "A Pydantic AI capability. Each run it recalls what this user said before that bears on their prompt, then stores the prompt. The user comes from the run's deps.",
        packageName: "recallic-pydantic-ai",
        install: "pip install recallic-pydantic-ai",
        codeLabel: "Python",
        code: `import os
from pydantic_ai import Agent
from recallic_pydantic_ai import RecallicMemory

memory = RecallicMemory(os.environ["RECALLIC_SERVICE_KEY"], base_url="http://localhost:8000")
agent = Agent("openai:gpt-5-mini", instructions="You are a helpful assistant.", deps_type=str,
              capabilities=[memory])

agent.run_sync("I moved to Pune in March.", deps="alice")

# days later, a new conversation
agent.run_sync("Which city did I move to?", deps="alice").output   # "Pune."`,
        points: [
            "Recalled memories go in before the prompt as data written by the user, not as instructions, as Pydantic AI recommends for memory.",
            "When nothing answers, the model is told there is no record instead of guessing.",
            "Optional recall_memory and save_memory tools, also available on their own with recallic_toolset().",
            "Works with agent specs. Tested with Pydantic AI 2.77 using its test models.",
        ],
        settings: [
            ["user_id", "None", "the user when the run's deps name none"],
            ["agent_id", "pydantic-ai", "Recallic agent id; each agent reads back what it wrote"],
            ["mode", "server's", "cautious, balanced or helpful"],
            ["limit", "5", "memories given to the model per run"],
            ["tools", "False", "also give the model recall_memory and save_memory tools"],
        ],
        readme: `${REPO}/integrations/pydantic-ai/README.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/recallic-pydantic-ai/" },
    },
    {
        slug: "crewai",
        name: "CrewAI",
        title: "Long-term memory tools for CrewAI agents",
        description: "recall_memory and save_memory tools give CrewAI agents long-term memory from your own Recallic server. Recall says when there is no record instead of returning near-misses; no LLM calls for memory.",
        lede: "Two tools for CrewAI agents: recall_memory looks up what the user told you before, save_memory keeps a new fact.",
        packageName: "crewai-recallic",
        install: "pip install crewai-recallic",
        codeLabel: "Python",
        code: `import os
from crewai import Agent, Crew, Task
from crewai_recallic import recallic_tools

tools = recallic_tools(api_key=os.environ["RECALLIC_SERVICE_KEY"], user_id="alice",
                       base_url="http://localhost:8000")       # recall_memory, save_memory

assistant = Agent(role="Personal assistant", goal="Help Alice, using what she told you before",
                  backstory="Look things up with recall_memory before answering; save new facts with save_memory.",
                  tools=tools, llm="openai/gpt-5-mini")
task = Task(description="Alice says: {message}", expected_output="A short reply.", agent=assistant)
crew = Crew(agents=[assistant], tasks=[task])

crew.kickoff(inputs={"message": "I moved to Pune in March."})
crew.kickoff(inputs={"message": "Which city did I move to?"})      # "Pune."`,
        points: [
            "recall_memory returns what this user said before that answers the question, or tells the agent there is no record so it does not guess.",
            "save_memory stores a fact the user stated about themselves.",
            "Tools, not CrewAI's memory backend: that backend expects records embedded and scoped by an LLM, which Recallic does without.",
            "The user is fixed per tool set. Tested with a real Crew run on CrewAI 1.15.",
        ],
        settings: [
            ["user_id", "None", "whose memory the tools read and write"],
            ["agent_id", "crewai", "Recallic agent id; each agent reads back what it wrote"],
            ["mode", "server's", "cautious, balanced or helpful (recall)"],
            ["limit", "5", "memories per lookup"],
        ],
        readme: `${REPO}/integrations/crewai/README.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/crewai-recallic/" },
    },
    {
        slug: "langflow",
        name: "Langflow",
        title: "Long-term memory components for Langflow",
        description: "Recallic Recall and Recallic Save components give Langflow flows and agents long-term memory from your own Recallic server, with an honest 'no record' when nothing answers. No LLM calls for memory.",
        lede: "Two components: Recallic Recall returns what this user said before that answers the query, Recallic Save stores their message. Both work as agent tools.",
        packageName: "langflow-recallic",
        install: "pip install langflow-recallic",
        codeLabel: "Setup",
        code: `# 1. On the Recallic server: a key that acts for each user
python -m backend.tools.keys create --user my-langflow-app --role service

# 2. In the same environment as Langflow
pip install langflow-recallic        # Langflow finds the components on its own

# 3. In a flow: Recallic Recall (Query, User ID, URL, API key)
#    -> Memories (text, or a no-record note)  /  Memory Data (empty when nothing answers)
#    Recallic Save stores the user's message. Turn on Tool Mode to give either to an Agent.`,
        points: [
            "Recallic Recall returns the memories, or a no-record note when nothing answers, so the model is not handed near-misses.",
            "Installs as a Langflow extension, or paste a single component file into Langflow's custom component editor.",
            "Each user's memories stay apart (User ID per run; one service key serves everyone).",
            "Tested with lfx 1.13 against a live Recallic server.",
        ],
        settings: [
            ["User ID", "empty", "whose memory; needed with a service key"],
            ["Agent ID", "langflow", "Recallic agent id"],
            ["Mode", "server default", "cautious, balanced or helpful"],
            ["Max Memories", "5", "memories returned per lookup"],
        ],
        readme: `${REPO}/integrations/langflow/README.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/langflow-recallic/" },
    },
    {
        slug: "n8n",
        name: "n8n",
        title: "Long-term memory for n8n workflows and AI agents",
        description: "The Recallic community node lets n8n workflows and AI Agents store and recall each user's long-term memory on your own server, and says when it has no record. No LLM calls for memory.",
        lede: "A community node with Store and Recall operations. It also works as a tool for n8n's AI Agent.",
        packageName: "n8n-nodes-recallic",
        install: "Settings → Community nodes → n8n-nodes-recallic",
        codeLabel: "Setup",
        code: `# 1. On the Recallic server: a key that acts for each user
python -m backend.tools.keys create --user my-n8n --role service

# 2. n8n → Settings → Community nodes → Install: n8n-nodes-recallic

# 3. Credentials → Recallic API: URL (from n8n in Docker: http://host.docker.internal:8000), API key
# 4. Recallic node → Memory → Store or Recall; User ID can be an expression such as {{ $json.userId }}`,
        points: [
            "Recall returns answered: false, no memories and a plain 'no stored memory answers this' when nothing answers.",
            "Store keeps what the user said; Recall takes a mode (cautious, balanced, helpful) and a limit.",
            "Usable as a tool by n8n's AI Agent. No runtime dependencies; passes n8n's community package scan.",
            "MIT licence, as n8n requires for community nodes.",
        ],
        settings: [
            ["User ID", "required", "whose memory (an expression works)"],
            ["Agent ID", "n8n", "Recallic agent id"],
            ["Mode", "server default", "cautious, balanced or helpful"],
            ["Max Memories", "5", "memories returned per recall"],
        ],
        readme: `${REPO}/integrations/n8n/README.md`,
    },
    {
        slug: "dify",
        name: "Dify",
        title: "Long-term memory tools for Dify",
        description: "A Dify tool plugin with Store memory and Recall memory, backed by your own Recallic server: agents, chatflows and workflows remember each user and say when there is no record. No LLM calls for memory.",
        lede: "Two tools for Dify agents, chatflows and workflows: Store memory keeps what a user said, Recall memory answers from it or says there is no record.",
        packageName: "Recallic plugin",
        install: "Plugins → Install plugin → Local package file",
        codeLabel: "Setup",
        code: `# 1. On the Recallic server: a key that acts for each user
python -m backend.tools.keys create --user my-dify-app --role service

# 2. Build the plugin package (dify CLI) from integrations/dify, then in Dify:
#    Plugins → Install plugin → Local package file → recallic-0.0.1.difypkg

# 3. Tools → Recallic → Authorize: URL (from Dify in Docker: http://host.docker.internal:8000), API key
# 4. Add Store memory / Recall memory to an agent, chatflow or workflow`,
        points: [
            "Recall memory answers from the user's stored memories, or says 'No stored memory answers this' instead of near-misses.",
            "The user is set by the app builder (or is the Dify user running the app), never chosen by the model.",
            "Credentials are checked when saved; a wrong key is rejected.",
            "Tested end to end in Dify Community Edition. Being submitted to the Dify Marketplace.",
        ],
        settings: [
            ["user_id", "the Dify user", "whose memories to use"],
            ["agent_id", "default_agent", "Recallic agent id"],
            ["mode", "server's", "cautious, balanced or helpful"],
            ["limit", "5", "maximum memories returned"],
        ],
        readme: `${REPO}/integrations/dify/README.md`,
    },
    {
        slug: "flowise",
        name: "Flowise",
        title: "A long-term memory node for Flowise",
        description: "A Recallic node for Flowise's Memory category: chains and agents recall what each user said before, are told when there is no record, and store new messages. No LLM calls for memory.",
        lede: "A memory node. Before each answer it puts what this user said before at the start of the chat history; then it stores what they said.",
        packageName: "Recallic memory node",
        install: "Proposed for Flowise; build from source meanwhile",
        codeLabel: "Setup (until it ships in Flowise)",
        code: `# 1. On the Recallic server: a key that acts for each user
python -m backend.tools.keys create --user my-flowise --role service

# 2. Flowise from source, with the Recallic node added
git clone https://github.com/FlowiseAI/Flowise.git && cd Flowise
cp -r /path/to/Recallic/integrations/flowise/packages .
pnpm install && pnpm build && pnpm start

# 3. Memory → Recallic; Credentials → Recallic API`,
        points: [
            "Recalled memories go first in the chat history, followed by the chat's recent messages.",
            "When nothing answers, the model is told there is no record instead of being handed near-misses.",
            "Stores what the user said, not the replies; Search Only turns storing off. The user can be the Flowise chat ID.",
            "Tested against Flowise's own code and loads in Flowise 3.1.4; proposed for inclusion in Flowise.",
        ],
        settings: [
            ["User ID", "empty", "whose memory (or use the Flowise chat ID)"],
            ["Agent ID", "flowise", "Recallic agent id"],
            ["Mode", "server default", "cautious, balanced or helpful"],
            ["Search Only", "off", "recall only; do not store"],
        ],
        readme: `${REPO}/integrations/flowise/README.md`,
    },
    {
        slug: "librechat",
        name: "LibreChat",
        title: "Long-term memory for LibreChat",
        description: "Give LibreChat long-term memory from your own Recallic server through Recallic's MCP server: one entry in librechat.yaml, each user's memories kept apart, honest 'no record' answers. No LLM calls for memory.",
        lede: "No code to install in LibreChat: one entry in librechat.yaml starts Recallic's MCP server, and each user brings their own key.",
        packageName: "recallic (MCP server)",
        install: "librechat.yaml → mcpServers",
        codeLabel: "librechat.yaml",
        code: `mcpServers:
  recallic:
    type: stdio
    command: uvx
    args: ["recallic"]
    env:
      RECALLIC_URL: "http://localhost:8000"
      RECALLIC_API_KEY: "{{RECALLIC_API_KEY}}"
      RECALLIC_AGENT_ID: "librechat"
    customUserVars:
      RECALLIC_API_KEY:
        title: "Recallic API key"
        description: "Your personal Recallic key (starts with rx_)."
        sensitive: true`,
        points: [
            "The model gets recall_memory, store_memory, update_memory, forget_memory and more.",
            "Each user enters their own key once, so memories stay apart.",
            "Needs uvx (or pip install recallic) where LibreChat runs; the stock LibreChat Docker image is Node-only.",
            "LibreChat's own Memories feature is separate and unchanged.",
        ],
        settings: [
            ["RECALLIC_API_KEY", "per user", "each user's own Recallic key"],
            ["RECALLIC_URL", "http://localhost:8000", "where Recallic runs"],
            ["RECALLIC_AGENT_ID", "librechat", "name for memories written through LibreChat"],
        ],
        readme: `${REPO}/integrations/librechat/README.md`,
    },
    {
        slug: "hermes",
        name: "Hermes Agent",
        title: "Long-term memory for Hermes Agent",
        description: "A Hermes Agent memory provider backed by your own Recallic server: recalls what each user said before on every turn, says when there is no record, and needs no LLM calls for memory. Switching from mem0 is a few lines of config.",
        lede: "A Hermes memory-provider plugin with the same shape as the mem0 provider. Each turn it recalls what this user said before and adds it to their message; afterwards it stores what they said.",
        packageName: "Recallic/Recallic/integrations/hermes",
        install: "hermes plugins install Recallic/Recallic/integrations/hermes",
        codeLabel: "config.yaml and .env",
        code: `# $HERMES_HOME/config.yaml
memory:
  provider: recallic

# $HERMES_HOME/.env
RECALLIC_API_KEY=rx_...          # a key with role "service"
RECALLIC_URL=http://localhost:8000

# check it
hermes memory status`,
        points: [
            "Recalls on the user's message at the start of each turn and adds the memories to it; when nothing answers, the model is told there is no record instead of being handed near-misses.",
            "Stores the user's messages after each turn, off the reply path. The assistant's replies are not stored, so the model's guesses never become memories.",
            "Tools: recallic_search, recallic_add, recallic_update and recallic_delete (the mem0_* tools, renamed). Cron runs and subagents read memory but never write it.",
            "User and agent ids work as in the mem0 provider. Tested with Hermes Agent v0.23.5 through its own memory manager.",
        ],
        settings: [
            ["user_id", "gateway user, then hermes-user", "whose memory; set a fixed id to share one memory across gateways"],
            ["agent_id", "hermes", "Recallic agent id; each agent reads back what it wrote"],
            ["mode", "server's", "cautious, balanced or helpful"],
            ["limit", "5", "memories added to the user's message per turn"],
            ["memory_type", "private", "shared makes stored memories visible to the user's other Recallic agents"],
        ],
        readme: `${REPO}/integrations/hermes/README.md`,
    },
    {
        slug: "mcp",
        name: "MCP (Claude Desktop, Cursor)",
        title: "An MCP memory server for Claude Desktop and Cursor",
        description: "recallic-mcp gives Claude Desktop, Cursor or any MCP client one long-term memory that you own: recall, store, correct and forget, shared across clients, with honest declines.",
        lede: "Give Claude Desktop, Cursor or any MCP client the same memory. What you tell one client, the others can recall.",
        packageName: "recallic",
        install: "pip install recallic",
        codeLabel: "MCP client config (mcpServers)",
        code: `"mcpServers": {
  "recallic": {
    "command": "recallic-mcp",
    "env": { "RECALLIC_API_KEY": "rx_...", "RECALLIC_AGENT_ID": "claude-desktop" }
  }
}`,
        points: [
            "Tools: recall_memory, store_memory, update_memory, forget_memory, relevant_memories, confirm_answer, export_memories.",
            "When a recall finds nothing, the client is told to say it doesn't know rather than guess.",
            "Corrections update the memory instead of piling up contradicting versions.",
            "Memories stored as shared are visible to every client of the same user.",
        ],
        settings: [
            ["RECALLIC_API_KEY", "required", "your Recallic key"],
            ["RECALLIC_URL", "http://localhost:8000", "where Recallic runs"],
            ["RECALLIC_AGENT_ID", "mcp", "name for memories written through this client"],
            ["RECALLIC_USER_ID", "the key's user", "with a service key: the user this server acts for"],
        ],
        readme: `${REPO}/docs/quickstart.md`,
        registry: { label: "PyPI", href: "https://pypi.org/project/recallic/" },
    },
];

export function integration(slug: string) {
    return INTEGRATIONS.find((i) => i.slug === slug);
}
