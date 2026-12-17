"""Extract display passages while preserving the original citation text."""
import re

STOP = set("a an of in on to it at as is be or by do me my i we us if than then they their please can you your many much have has had what which could would should where when who why does did how the and for are was were from with about that this have tell give explain according document handbook".split())
FOOTNOTES = "¹²³⁴⁵⁶⁷⁸⁹"


def terms(text):
    return set(re.findall(r"[\w-]+", text.casefold())) - STOP


def clean_display_text(text):
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        stripped = re.sub(r"^\d+\s+.{0,100}?NASA SYSTEMS ENGINEERING HANDBOOK\s+", "", stripped, flags=re.I)
        stripped = re.sub(r"\s*(?:[·–-]\s*)?(?:confidential|copyright|all rights reserved).*?$", "", stripped, flags=re.I)
        if re.fullmatch(r"(?:page\s*)?\d+", stripped, re.I):
            continue
        if re.search(r"NASA/SP[-\s]?\d|NASA SYSTEMS ENGINEERING HANDBOOK|National Aeronautics and Space Administration", stripped, re.I):
            continue
        if re.search(r"\b(?:copyright|confidential|all rights reserved)\b", stripped, re.I) and len(stripped) < 120:
            continue
        lines.append(re.sub(rf"^[{FOOTNOTES}]+(?:\s+|$)", "", stripped))
    cleaned = " ".join(lines)
    cleaned = re.sub(r"(?<=\w)-\s+(?=\w)", "", cleaned)
    cleaned = re.sub(rf"[{FOOTNOTES}]+(?=\s|$)", "", cleaned)
    return " ".join(cleaned.split())


def excerpts(question, text):
    cleaned = clean_display_text(text)
    if not re.search(r"\b(?:email|phone|contact|number|url|website|linkedin)\b", question, re.I):
        cleaned = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "", cleaned)
        cleaned = re.sub(r"(?:\+?\d[\d() .-]{7,}\d)", "", cleaned)
        cleaned = re.sub(r"(?:https?://|www\.|linkedin\.com/)\S+", "", cleaned)
        cleaned = " ".join(cleaned.split())
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“])", cleaned)
    query = terms(question)
    complete = [(i,s) for i,s in enumerate(sentences) if re.search(r'[.!?]["”)]?$',s)]
    ranked = sorted(complete or list(enumerate(sentences)), key=lambda pair: -len(query & terms(pair[1])))
    return [s for _, s in sorted([(i,s) for i,s in ranked if query & terms(s)][:2])]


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
