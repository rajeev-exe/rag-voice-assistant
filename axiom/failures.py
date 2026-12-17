"""Stage attribution uses supplied labels and recorded stage outputs."""
def diagnose(trace, answer, expected="", relevant=(), source_problem=""):
    wanted = set(relevant)
    stage, action, status = "unconfirmed", "Supply relevant chunk IDs and an expected answer.", "unconfirmed"
    ranking = (trace.get("attempts") or [{}])[-1]
    if source_problem:
        stage, action, status = "source data", "Review the labelled source with its owner.", "reviewer reported"
    elif trace.get("citations_valid") is False:
        stage, action, status = "citation mismatch", "Inspect the generator output and available citation IDs.", "observed invalid ID"
    elif trace.get("support_validation") == "failed":
        stage, action, status = "unsupported claim", "Review the rejected claim against its cited evidence.", "heuristic warning"
    elif wanted:
        status = "labelled comparison"
        if not wanted <= set(trace["retrieved"]):
            stage, action = "retrieval", "Inspect keyword and semantic candidates against the labelled chunks."
            pooled = set(ranking.get("bm25",[])) | set(ranking.get("dense",[]))
            if not pooled.intersection(wanted) and trace.get("mode")=="bm25":
                stage,action = "keyword retrieval", "Inspect exact query tokens, chunk boundaries and parsed text."
            elif not pooled.intersection(wanted) and trace.get("mode")=="dense":
                stage,action = "semantic retrieval", "Inspect embedding availability and whether the source was represented."
            if wanted <= pooled and trace.get("mode") == "hybrid":
                stage, action = "rank fusion", "Compare individual ranks and the fusion cutoff."
        elif "reranked" in trace and not wanted <= set(trace["reranked"][:trace.get("k",5)]):
            stage, action = "reranking", "Compare the pre-rerank and post-rerank positions."
        elif not wanted <= set(trace["context"]):
            stage, action = "context assembly", "Check the budget and evidence selection."
        elif trace.get("citations_valid") is False:
            stage, action = "citation mismatch", "Review the cited chunk IDs."
        elif trace.get("support_validation") == "failed":
            stage, action = "unsupported claim", "Compare the claim and its cited evidence."
        elif expected and expected.casefold() not in answer.casefold():
            stage = "potential generation failure" if wanted <= set(trace["llm_context"]) else "answer construction"
            action, status = "Review the answer for equivalent wording and check the reference.", "requires human review"
        else:
            stage, action = "labelled evidence retained", "Review factual correctness separately."
    elif trace.get("status") == "refused":
        stage, action = "possible insufficient evidence", "Label evidence that should have answered the question."
    return {"stage":stage, "action":action, "verification":status}
