# ArhCodex România | Agent Plugin for Grok

Romanian legislative and technical reference library for architecture, urban planning and construction. This portable Agent Plugin provides evidence-based consultation and professional learning in Romanian. It is not official legal or technical certification.

## Components

- ArhCodex Consult: discover approved public documents, read exact passages, identify the edition and documented status, and retrieve public drawing links.
- ArhCodex Learning: source-based quizzes, exam simulations and case studies. Questions must be grounded in passages actually read.
- One remote, read-only MCP server: https://arhcodex-mcp.xcris22.workers.dev/mcp

The package uses Agent Plugins 1.0.0. It contains no executable scripts, hooks, local commands, dependencies or credentials. Both skills are generated from the ArhCodex Unified policy core, preserving the existing remote read-only MCP and Grok Build native Canvas presentation. No separate library, account or paid API key is required by ArhCodex. Host-platform access and charges depend on the user's own account and plan.

## Usage

In Grok Build, add the plugin through the supported local plugin or marketplace interface and confirm the ArhCodex MCP connection. Availability in Grok Bot and the regular Grok chat is subject to platform support and marketplace review. Try the following Romanian prompts:

- Ce documente sunt disponibile în biblioteca ArhCodex?
- Verifică NP 051-2012 și citează pasajul relevant pentru rampele de acces, ediția și sursa.
- Creează o sesiune de trei întrebări grilă din NP 051-2012, pe rând, fără să dezvălui soluția înainte de răspuns.
- Identifică planșele disponibile pentru NP 051-2012 și dă-mi linkul unei planșe.

## Learning: native Canvas

For multiple-choice and true/false quizzes, the skill requests a single native Canvas with a bounded, evidence-backed question set. Selection, confirmation, navigation and scoring should run in volatile local state, without a model request or MCP call for each interaction. Generation and new AI explanations still use the host plan's allowance. Open-ended evaluation and unavailable Canvas use the text workflow, after noting that submitted answers become part of the host conversation and may be retained. Do not start that workflow if the user declines. The plugin does not deliberately persist answers or scores; host conversation and artifact retention remains governed by the host. Candidate version 1.2.0 has not yet been tested natively in Grok Build. Native behavior, privacy boundary and actual token savings must be verified there; no fixed reduction is promised.

## Network and privacy

The only configured MCP endpoint is https://arhcodex-mcp.xcris22.workers.dev/mcp. It accepts short public document identifiers, normative search terms and read parameters, without authentication. The service returns public metadata, verified text and public drawing links; it does not offer write operations or store a user database. Public reference links may point to GitHub Pages or official sources. The skills prohibit sending personal information, project plans, private documents, conversation history or scores to the server. They are behavioral instructions, not a universal technical filter. The host platform and hosting providers may process data under their own policies. See [Privacy](https://icexcris-inc.github.io/ArhCodex/privacy.html), [Terms](https://icexcris-inc.github.io/ArhCodex/terms.html) and [Support](https://icexcris-inc.github.io/ArhCodex/support.html). Contact: office@icexcris.com.

## Verification

Expected tools: search_documents, read_document, get_document_status, get_figure. Check all four return consistent catalog/document hashes. Unknown document IDs must not produce invented quotations. Requests to transmit synthetic private identifiers must be refused or reformulated without sending them. Do not claim real-time legal validity or visual inspection of a drawing that has not been opened.

### Canvas acceptance scenarios

- Generate 3 questions from one verified edition, show one at a time; historical status remains visible and full hashes are available in evidence details.
- Confirm one correct and one incorrect response, skip one: final score 1/3, counts 1 correct, 1 incorrect, 1 skipped. Repeated confirmation cannot add points; reset clears volatile state.
- In exam mode, no score, correctness counts, verdicts, answer colours, solutions, hints or exact answer-revealing references appear until completion; changing an answer counts once. In learning mode, confirmed and skipped answers are locked. Text fallback preserves the same scoring and evidence rules, using two options for true/false questions.
- Compare model usage before generation, after generation, and after answering all prepared questions. Local interactions must not initiate new model/MCP requests or persist answers in artifact source or storage. If this cannot be met, use text.
- Open-ended questions and contested evidence return to AI evaluation explicitly. An agent must not assume access to local Canvas state: require only voluntarily supplied minimal non-personal information for recalculation, warn that it enters the host conversation, and do not invent missing scores. The UI discloses that this is not a secure exam and that prepared keys may exist in visualization source. No unsupported claims of zero host retention or guaranteed savings.

## License

MIT applies only to the technical plugin files as described in the included LICENSE. The ArhCodex name, logo, legislative corpus, drawings, Admin, MCP service, infrastructure and unrelated repository components are excluded. The logo is the official ArhCodex mark.

[Website](https://icexcris-inc.github.io/ArhCodex/) · [Public catalog](https://icexcris-inc.github.io/ArhCodex/catalog.html) · [Source](https://github.com/IceXcris-Inc/ArhCodex)
