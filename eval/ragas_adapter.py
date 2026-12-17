"""Optional RAGAS input adapter for the fixed synthetic lab. No judge is loaded."""
import json
from .lab import ROOT


def dataset(strategy="Hybrid"):
    from ragas import EvaluationDataset
    results=json.loads((ROOT/"results.json").read_text())[strategy]["rows"]
    cases={c["id"]:c for c in json.loads((ROOT/"gold.json").read_text())}
    corpus=json.loads((ROOT/"corpus.json").read_text())
    return EvaluationDataset.from_list([
        {"user_input":cases[row["id"]]["question"],"response":row["answer"],
         "reference":cases[row["id"]]["expected_answer"],
         "retrieved_contexts":[corpus[d] for d in row["context_documents"]]}
        for row in results])
