# Multi-Agent Operations V2

## Pre-upgrade audit

Baseline local and remote main matched at `c32901eefa0e5f0d718183065ff48a133c4cea16`.

| Area | Existing implementation and risk |
| --- | --- |
| scheduler.py, host.py | One supervised Worker, periodic reads, process timeout, manual recovery and shared pause. Any unknown token charge can block the entire day. Browser availability gates dispatch. |
| browser.py, mcp.py | Project Chrome identity and profile, scoped MCP observations, single session lock and drained handoff. A stalled MCP reply can stall handoff. |
| db.py, migrations | Versioned SQLite migrations, appendable evidence, store/profile registration and backups. No queue dependencies or role assignment. |
| business.py, commerce.py | Scoped evidence, entity entry, draft quotation, sourced profit calculation and listing diff. Local evidence entry alone does not establish a platform capability. |
| workflows.py, workflows/, platforms/ | Fifteen business plans and platform adapters. Existing scheduler executes scoped observations. Plans describe additional steps for operators. |
| .agents/skills/, knowledge/, AGENTS.md | Task-specific instructions, local evidence and permission rules. Promotion and retrieval of verified operational corrections are manual. |
| deploy/ubuntu/, tests/ | Server and native desktop supervision, backups and smoke tests. Existing tests do not establish multi-Agent or live business acceptance. |
