# AI orchestration and agentic RAG

Distinguish the current fixed workflow from proposed agentic retrieval.



Read the existing detailed reference: [AI orchestration and agentic RAG](../docs/HOW_RAG_BRIDGE_WORKS.md). Relevant code: `app.py, axiom/routing.py`.

**Practical exercise:** Find the bounded provider fallback and follow-up heuristic in code.

**Interview question:** Why is this not an autonomous multi-agent system?

When a user asks “explain that,” the code can prepend the previous question. It follows the same retrieval steps again. There is no planner choosing tools, searching the web or recursively acting on the document. The provider may return text or a refusal. Citation checks constrain which source IDs reach the user.

Consider a potential future corrective retrieval step. First define a failure signal and a maximum number of retries. Compare the proposed method against the current fixed workflow on fresh questions. Count correct refusals and additional latency as well as page retrieval. This remains a proposal.
