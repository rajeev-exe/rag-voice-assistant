# Two-minute explanation

RAG Bridge is a CPU-first document question-answering prototype for a laptop. Its initial corpus includes NASA's Systems Engineering Handbook, an AI project blueprint and a synthetic IT policy. The same ingestion path accepts PDF, TXT and Markdown. The parser records a source filename and physical page, then splits extracted text into overlapping word windows.

At query time, BM25 retrieves by terms; an optional BGE-small model produces 384-dimensional embeddings for semantic search. Hybrid retrieval combines the two rankings with reciprocal rank fusion. Users can restrict the document scope. The app displays the actual passages. If an authorized Groq account is configured, the app can send only the question and selected passages to a hosted generator and check whether the resulting citation IDs exist. The local evidence-only mode works without an API key. A valid ID does not prove the cited passage supports the claim.

I built the retrieval pipeline and application; I did not train the language model. The index and embedding build have run locally, but Groq generation and voice transcription are not yet verified with live credentials. The evaluation set is small, its page labels are incomplete, and this prototype has no authentication or tenant isolation. Those limitations guide the next engineering work.

# Three-minute demonstration

1. Start `.venv/bin/python run.py all`; open http://127.0.0.1:8501. Show Overview and explain local versus hosted processing.
2. Open Knowledge Studio; show the document inventory, search for a term in Chunk Explorer, and locate the displayed physical page in the handbook. Explain PDF extraction limitations.
3. Open AI Assistant. Select the NASA category, select BM25 and evidence-only, and ask what logical decomposition means. Open the passages and check them against the handbook.
4. If vectors are present, switch to dense or hybrid and compare results. Explain that scores are ranking signals, not probabilities.
5. Open Evaluation Lab. Explain the meaning of labelled-page hit@5 and why the small results do not prove answer correctness.
6. Open Voice Intelligence and show recording and transcript controls. Explain that live transcription needs a key and browser playback has not been verified on this device. Never submit sensitive audio without permission.
7. Close with limitations: citation existence is not claim support, no production access controls exist, and retrieval labels require independent review.
