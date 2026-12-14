# Project overview

Understand the actual local-first product and its boundaries.



Read the existing detailed reference: [Project overview](../docs/ARCHITECTURE.md). Relevant code: `app.py, axiom/core.py`.

**Practical exercise:** Trace a question from a source chunk to the displayed result.

**Interview question:** How is this project different from training a language model?

A useful first demonstration is “What is logical decomposition?” over the NASA handbook. Open the cited physical page and ask whether the highlighted sentence actually supports the answer. Switch off external inference and repeat. You can still inspect the retrieved evidence when hosted generation is unavailable.

Knowledge Studio owns the document lifecycle. AI Assistant and Voice Intelligence share retrieval and conversation logic. Developer Observatory exposes the workings of the prototype, including rank comparisons, a vector projection and the Reader. Source documents and engineering notes serve different audiences and are stored separately.
