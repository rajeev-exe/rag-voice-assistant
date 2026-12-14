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
