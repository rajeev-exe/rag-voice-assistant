# Current status and limitations

The current local knowledge store contains one NASA handbook with 734 chunks. A new 734 × 384 vector index was built during this session. Historical reports describe a different three-document corpus; do not present those counts as current.

Verified locally: 38 unit tests, the Reader allowlist and previous/next behavior through Streamlit AppTest, evidence-only NASA query display, and HTTP 200 health checks for each launcher. A mocked test verifies fallback after a 429, and another shows that conflicting passages can both be retrieved; contradiction detection is not implemented. Live Groq and OpenRouter generation and live audio transcription remain unverified because keys are not configured. Browser playback and real microphone tests are unverified.

The current retrieval evaluation has 20 answerable NASA cases and incomplete page labels. BM25, dense and hybrid results are exploratory and do not measure answer correctness or refusal. The resort handbook, answer sheet and 38-question test set were absent, so those tests were not run.

Live interim transcription, reactive visualization, automatic playback and continuous conversation are unavailable or unverified. Calibrated match percentages, evidence-strength thresholds, passage-level support checking, contradiction analysis, reranking and a 2D embedding map are not implemented. Citation-ID validity does not prove that a claim is supported. Authentication and tenant isolation are not implemented.

Read the complete history in [HANDOFF](../HANDOFF.md). Exercise: run `.venv/bin/python run.py doctor`. Interview question: why is a passing retrieval test not a verified generated answer?
