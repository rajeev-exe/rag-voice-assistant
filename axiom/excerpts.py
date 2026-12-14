"""Extract display passages while preserving the original citation text."""
import re

STOP = set("what which could would should where when who why does did how the and for are was were from with about that this have tell give explain according document handbook nasa systems engineering".split())


def terms(text):
    return set(re.findall(r"[\w-]+", text.casefold())) - STOP


def excerpts(question, text):
    text = re.sub(r"^\d+\s+.{0,100}?NASA SYSTEMS ENGINEERING HANDBOOK\s+", "", text)
    cleaned = re.sub(r"(?<=[a-z])-\s+(?=[a-z])", "", text)
    cleaned = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹]+(?=\s|$)", "", cleaned)
    cleaned = " ".join(cleaned.split())
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“])", cleaned)
    query = terms(question)
    ranked = sorted(enumerate(sentences), key=lambda pair: -len(query & terms(pair[1])))
    return [s for _, s in sorted([(i,s) for i,s in ranked if query & terms(s)][:3])]


def numeric_disagreements(question, evidence):
    """Find identically worded statements with different numeric literals across sources."""
    patterns = {}
    differences = []
    for index,(source, _, text, _) in enumerate(evidence, 1):
        for sentence in excerpts(question, text):
            pattern, count = re.subn(r"\b\d+(?:\.\d+)?\b", "{value}", sentence.casefold())
            if not count:
                continue
            for other, other_source, other_text in patterns.get(pattern, []):
                if source != other_source and sentence.casefold() != other_text.casefold():
                    differences.append((other, other_text, index, sentence))
            patterns.setdefault(pattern, []).append((index, source, sentence))
    return differences
