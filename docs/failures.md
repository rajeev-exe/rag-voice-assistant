# Reading a failure record

Thumbs-down marks the saved answer in the current workspace. Diagnose displays the original question, rewrite, answer, candidate IDs, selected context and context transmitted to a generator. Supply expected chunk IDs and an answer fragment to compare against the recorded turn. A phrase mismatch needs human review. The optional API source-problem field captures a reviewer's report of incorrect source data.

Inspect extraction events and the document map if the expected passage has no chunk. Inspect exact tokens and dense candidates if its chunk exists but was missed. Check fusion, reranking and final context in order. A model can produce the wrong claim even when the correct passage reached it. Citation validity checks ID membership. The separate support heuristic checks terms, numbers, identifiers and negation. Neither establishes entailment.

The Developer export contains per-failure categories and statuses. It excludes text, document names, chunk IDs, owners and timestamps. A full conversation export in Settings intentionally contains the conversation and evidence. Both exports require a user action.
