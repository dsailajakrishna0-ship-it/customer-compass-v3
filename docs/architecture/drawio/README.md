# draw.io copies of the architecture diagrams

One diagram, one question. The Mermaid block in each `.md` file is the master; each `.drawio` file is an editable copy (open in diagrams.net). Change the Mermaid first, then the copy.

Colours follow the `classDef` and `box` colours of the Mermaid source.

| # | Diagram (Mermaid master) | draw.io | Question it answers |
| --- | --- | --- | --- |
| 1 | [10.1 Level 1: system context](../diagrams/10-c4-context-container-component.md#101-level-1-system-context) | [drawio](10-c4-context-container-component-1-system-context.drawio) | Who uses Customer Compass V3 and which outside services does it rely on? |
| 2 | [10.2 Level 2: containers](../diagrams/10-c4-context-container-component.md#102-level-2-containers) | [drawio](10-c4-context-container-component-2-containers.drawio) | What are the deployable units and data stores of V3, and how do they talk? |
| 3 | [10.3 Level 3: components of the API, chat path](../diagrams/10-c4-context-container-component.md#103-level-3-components-of-the-api-chat-path) | [drawio](10-c4-context-container-component-3-api-components-chat.drawio) | Which API components does a plain chat request pass through? |
| 4 | [10.4 Level 3: components of the API, agent path](../diagrams/10-c4-context-container-component.md#104-level-3-components-of-the-api-agent-path) | [drawio](10-c4-context-container-component-4-api-components-agent.drawio) | How do the agent and supervisor reach the approval gate and the only write? |
| 5 | [11.1 Grounded RAG chat, with the guard path and the failure path](../diagrams/11-sequence-diagrams.md#111-grounded-rag-chat-with-the-guard-path-and-the-failure-path) | [drawio](11-sequence-diagrams-1-grounded-rag-chat.drawio) | How is a cited answer produced, refused or failed safely? |
| 6 | [11.2 Tool-calling chat over MCP, with the confirmation rule and the error path](../diagrams/11-sequence-diagrams.md#112-tool-calling-chat-over-mcp-with-the-confirmation-rule-and-the-error-path) | [drawio](11-sequence-diagrams-2-tool-chat-mcp.drawio) | How does the model use tools, and why can it not confirm a write itself? |
| 7 | [11.3 Agent recommend, then approve or confirm, with a durable pause](../diagrams/11-sequence-diagrams.md#113-agent-recommend-then-approve-or-confirm-with-a-durable-pause) | [drawio](11-sequence-diagrams-3-agent-approval-pause.drawio) | How does the agent reach an approval gate that survives an API restart? |
| 8 | [11.4 Multi-source question with routing (E1, strategy route)](../diagrams/11-sequence-diagrams.md#114-multi-source-question-with-routing-e1-strategy-route) | [drawio](11-sequence-diagrams-4-multi-source-routing.drawio) | How is a question routed to knowledge bases, and what if the router fails? |
| 9 | [12.1 Account follow-up agent run (recommend, pause, confirm)](../diagrams/12-state-machines.md#121-account-follow-up-agent-run-recommend-pause-confirm) | [drawio](12-state-machines-1-agent-run-states.drawio) | What is the life of one agent run from request to task or decline? |
| 10 | [12.2 Tool call audit status (create_followup_task and read tools)](../diagrams/12-state-machines.md#122-tool-call-audit-status-create_followup_task-and-read-tools) | [drawio](12-state-machines-2-tool-audit-status.drawio) | Which statuses does a tool call get in the audit log? |
| 11 | [12.3 Document ingestion run](../diagrams/12-state-machines.md#123-document-ingestion-run) | [drawio](12-state-machines-3-ingestion-run-states.drawio) | When is the old document index replaced during ingestion? |
| 12 | [12.4 Conversation (E4)](../diagrams/12-state-machines.md#124-conversation-e4) | [drawio](12-state-machines-4-conversation-states.drawio) | How is a conversation created, used, expired and deleted? |
| 13 | [12.5 Comparison-lab agent run (E5.5)](../diagrams/12-state-machines.md#125-comparison-lab-agent-run-e55) | [drawio](12-state-machines-5-lab-agent-run-states.drawio) | Which statuses does the comparison-lab agent run go through? |
| 14 | [13.1 Logical ERD](../diagrams/13-data-model-with-pii.md#131-logical-erd) | [drawio](13-data-model-with-pii-1-logical-erd.drawio) | Which entities and vector chunk record exist, and where is the PII? |
