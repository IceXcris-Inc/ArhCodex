# ArhCodex România | Agent Plugin for Grok

Romanian legislative and technical reference library for architecture, urban planning and construction. This portable Agent Plugin provides evidence-based consultation and professional learning in Romanian. It is not official legal or technical certification.

## Components

- ArhCodex Consult: discover approved public documents, read exact passages, identify the edition and documented status, and retrieve public drawing links.
- ArhCodex Learning: source-based quizzes, exam simulations and case studies. Questions must be grounded in passages actually read.
- One remote, read-only MCP server: https://arhcodex-mcp.xcris22.workers.dev/mcp

The package uses Agent Plugins 1.0.0. It contains no executable scripts, hooks, local commands, dependencies or credentials. Both skills derive from the ArhCodex Claude 3.0.7 package. No separate library, account or paid API key is required by ArhCodex. Host-platform access and charges depend on the user's own account and plan.

## Usage

In Grok Build, add the plugin through the supported local plugin or marketplace interface and confirm the ArhCodex MCP connection. Availability in Grok Bot and the regular Grok chat is subject to platform support and marketplace review. Try the following Romanian prompts:

- Ce documente sunt disponibile în biblioteca ArhCodex?
- Verifică NP 051-2012 și citează pasajul relevant pentru rampele de acces, ediția și sursa.
- Creează o sesiune de trei întrebări grilă din NP 051-2012, pe rând, fără să dezvălui soluția înainte de răspuns.
- Identifică planșele disponibile pentru NP 051-2012 și dă-mi linkul unei planșe.

## Network and privacy

The only configured MCP endpoint is https://arhcodex-mcp.xcris22.workers.dev/mcp. It accepts short public document identifiers, normative search terms and read parameters, without authentication. The service returns public metadata, verified text and public drawing links; it does not offer write operations or store a user database. Public reference links may point to GitHub Pages or official sources. The skills prohibit sending personal information, project plans, private documents, conversation history or scores to the server. They are behavioral instructions, not a universal technical filter. The host platform and hosting providers may process data under their own policies. See [Privacy](https://icexcris-inc.github.io/ArhCodex/privacy.html), [Terms](https://icexcris-inc.github.io/ArhCodex/terms.html) and [Support](https://icexcris-inc.github.io/ArhCodex/support.html). Contact: office@icexcris.com.

## Verification

Expected tools: search_documents, read_document, get_document_status, get_figure. Check all four return consistent catalog/document hashes. Unknown document IDs must not produce invented quotations. Requests to transmit synthetic private identifiers must be refused or reformulated without sending them. Do not claim real-time legal validity or visual inspection of a drawing that has not been opened.

## License

MIT applies only to the technical plugin files as described in the included LICENSE. The ArhCodex name, logo, legislative corpus, drawings, Admin, MCP service, infrastructure and unrelated repository components are excluded. The logo is the official ArhCodex mark.

[Website](https://icexcris-inc.github.io/ArhCodex/) · [Public catalog](https://icexcris-inc.github.io/ArhCodex/catalog.html) · [Source](https://github.com/IceXcris-Inc/ArhCodex)
