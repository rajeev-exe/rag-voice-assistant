# Start here

Read in order. The repository is the source of truth; earlier measurements are historical, not promises. Never upload private data or enable billing without authorization.

1. [Project overview](01_PROJECT_OVERVIEW.md) — Understand the actual local-first product and its boundaries. **Effort:** 5–10 minutes. **Code:** [app.py](../app.py) and [axiom/core.py](../axiom/core.py). **Exercise:** Trace a question from a source chunk to the displayed result. **Interview:** How is this project different from training a language model?

2. [Installation and execution](02_INSTALLATION_AND_EXECUTION.md) — Start the app and reproduce diagnostics safely. **Effort:** 5–10 minutes. **Code:** `run.py, start.sh`. **Exercise:** Run doctor and the test suite. **Interview:** What does an HTTP health check verify?

3. [Free API configuration](03_FREE_API_CONFIGURATION.md) — Understand opt-in provider access, privacy and limits. **Effort:** 5–10 minutes. **Code:** `axiom/config.py, axiom/routing.py`. **Exercise:** Run test-providers with authorization disabled and verify no request is sent. **Interview:** Why does a key alone not authorize external data transfer?

4. [Pipeline 01: Knowledge Studio](04_PIPELINE_01_KNOWLEDGE_STUDIO.md) — Follow file validation, extraction, chunks and index persistence. **Effort:** 5–10 minutes. **Code:** `axiom/core.py, axiom/store.py`. **Exercise:** Upload a non-confidential small text file and inspect its chunks. **Interview:** Why overlap windows and store physical page numbers?

5. [Pipeline 02: AI Assistant](05_PIPELINE_02_AI_ASSISTANT.md) — Understand BM25, embeddings, rank fusion, grounding and citations. **Effort:** 5–10 minutes. **Code:** `axiom/core.py, axiom/routing.py`. **Exercise:** Ask a question in evidence-only mode and inspect the source passage. **Interview:** Why does a valid citation ID not prove a claim?

6. [Pipeline 03: Voice Intelligence](06_PIPELINE_03_VOICE_INTELLIGENCE.md) — Follow local streaming, optional external recording transcription and device checks. **Effort:** 5–10 minutes. **Code:** `axiom/voice.py, app.py`. **Exercise:** Review the transcript and playback checklist; use only authorized audio. **Interview:** Why is batch transcription not live streaming?

7. [Python code walkthrough](07_PYTHON_CODE_WALKTHROUGH.md) — Connect the code to inputs, outputs and failure handling. **Effort:** 5–10 minutes. **Code:** `axiom/core.py, axiom/store.py, axiom/routing.py`. **Exercise:** Trace Store.add and its snapshot update. **Interview:** Why are a dataclass and context manager useful here?

8. [AI models and algorithms](08_AI_MODELS_AND_ALGORITHMS.md) — Understand the purpose of BM25, embeddings, cosine and fusion. **Effort:** 5–10 minutes. **Code:** `axiom/core.py`. **Exercise:** Compute a two-item reciprocal-rank fusion example by hand. **Interview:** Why do we not add raw BM25 and cosine scores?

9. [System design and architecture](09_SYSTEM_DESIGN_AND_ARCHITECTURE.md) — Understand local boundaries and scaling constraints. **Effort:** 5–10 minutes. **Code:** `app.py, axiom/store.py`. **Exercise:** Sketch how a document and question move through the system. **Interview:** Which component would need replacement first for large collections?

10. [AI orchestration and agentic RAG](10_AI_ORCHESTRATION_AND_AGENTIC_RAG.md) — Distinguish the current fixed workflow from proposed agentic retrieval. **Effort:** 5–10 minutes. **Code:** `app.py, axiom/routing.py`. **Exercise:** Find the bounded provider fallback and follow-up heuristic in code. **Interview:** Why is this not an autonomous multi-agent system?

11. [AI evaluation and testing](11_AI_EVALUATION_AND_TESTING.md) — Read retrieval metrics and their limitations. **Effort:** 5–10 minutes. **Code:** `eval/compare.py, tests/`. **Exercise:** Run the evaluation and inspect the per-question output. **Interview:** How does page hit differ from answer faithfulness?

12. [Interview questions and answers](12_INTERVIEW_QUESTIONS_AND_ANSWERS.md) — Practice 100 implementation-specific questions and the top 25. **Effort:** 5–10 minutes. **Code:** `docs/INTERVIEW_GUIDE.md`. **Exercise:** Answer the top 25 aloud without reading. **Interview:** Explain the project and its most important limitation.

13. [Project demonstration script](13_PROJECT_DEMONSTRATION_SCRIPT.md) — Tell a truthful two-minute story and run the three-minute demo. **Effort:** 5–10 minutes. **Code:** `app.py`. **Exercise:** Rehearse a demo without an external key. **Interview:** How do you prove the displayed citation is useful?

14. [Current status and limitations](14_CURRENT_STATUS_AND_LIMITATIONS.md) — Separate implemented features from verified behavior. **Effort:** 5–10 minutes. **Code:** `HANDOFF.md, docs/FINAL_IMPLEMENTATION_REPORT.md`. **Exercise:** Compare current doctor output with the historic results. **Interview:** Which claims require a real provider or browser?

15. [Troubleshooting](15_TROUBLESHOOTING.md) — Diagnose common local, model and provider failures. **Effort:** 5–10 minutes. **Code:** `run.py, axiom/config.py`. **Exercise:** Check whether your knowledge store has a valid semantic index. **Interview:** What happens when an external provider fails?

16. [Future product roadmap](16_FUTURE_PRODUCT_ROADMAP.md) — Prioritize independently validated quality and access control before commercial scale. **Effort:** 5–10 minutes. **Code:** `docs/REQUIREMENTS.md`. **Exercise:** Pick one risk and write an acceptance test. **Interview:** What is needed for multi-tenant isolation?

17. [Learning checklist](17_LEARNING_CHECKLIST.md) — Practice each pipeline and identify topics that need more work. **Effort:** 5–10 minutes. **Code:** `tests/, docs/INTERVIEW_GUIDE.md`. **Exercise:** Explain each function to an interviewer using one actual example. **Interview:** How do verification and validation differ?
