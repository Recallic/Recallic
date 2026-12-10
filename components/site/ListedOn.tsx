/* Where Recallic is listed: live, approved listings only (each link opens the listing itself).
   Add a row here only after the listing is public; pending submissions stay out. */
export const LISTINGS = [
    { name: "LangChain docs", href: "https://docs.langchain.com/oss/python/integrations/middleware" },
    { name: "Dify Marketplace", href: "https://marketplace.dify.ai/plugins/recallic/recallic" },
    { name: "MCP Registry", href: "https://registry.modelcontextprotocol.io/v0/servers?search=com.recallic/recallic" },
    { name: "Glama", href: "https://glama.ai/mcp/servers/Recallic/Recallic" },
    { name: "Hermes Agent", href: "https://github.com/NousResearch/hermes-agent/blob/main/plugin-catalog/recallic.yaml" },
    { name: "awesome-ai-agents", href: "https://github.com/slavakurilyak/awesome-ai-agents/blob/main/catalog/categories/long-term-memory.md" },
];

export function ListedOn({ className = "" }: { className?: string }) {
    return (
        <p className={`text-[14px] text-ink-2 ${className}`}>
            <span className="mr-2">Listed in</span>
            {LISTINGS.map((l, i) => (
                <span key={l.name}>
                    {i > 0 && <span aria-hidden="true" className="mx-2 text-ink-3">·</span>}
                    <a href={l.href} target="_blank" rel="noopener noreferrer"
                       className="font-medium text-ink underline-offset-4 hover:text-accent hover:underline">{l.name}</a>
                </span>
            ))}
        </p>
    );
}
