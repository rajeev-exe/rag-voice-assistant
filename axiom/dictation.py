"""Shared live-dictation vocabulary and Google Live setup helpers."""
import json
from collections import Counter
from .excerpts import terms


def dictation_hints(documents, chunks, limit=1000):
    hints = [document["name"] for document in documents]
    counts = Counter()
    for chunk in chunks:
        counts.update(term for term in terms(chunk.text) if len(term) > 2)
    hints.extend(term for term, _ in counts.most_common(max(0, limit - len(hints))))
    return hints[:limit]


def cloud_setup(hints):
    return {
        "setup": {
            "model": "models/gemini-transcribe-live-1",
            "generationConfig": {"responseModalities": ["TEXT"]},
            "inputAudioTranscription": {
                "languageCodes": ["en-US", "en-IN"],
                "customVocabulary": hints,
                "mode": "VERBATIM",
            },
        }
    }


def parse_cloud_message(raw):
    try:
        message = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return None
    error = message.get("error")
    if error:
        code = error.get("code") if isinstance(error, dict) else None
        text = error.get("message", "") if isinstance(error, dict) else str(error)
        if code == 429 or "rate" in text.casefold() or "quota" in text.casefold():
            return {"type": "error", "message": "Rate limit reached. Try again later."}
        return {"type": "error", "message": "Cloud dictation unavailable. Typed chat still works."}
    content = message.get("serverContent", {})
    # A committed segment takes precedence over a concurrent preview.
    final = content.get("inputTranscription")
    if final and final.get("text") is not None:
        return {"type": "final", "text": final["text"]}
    interim = content.get("interimInputTranscription")
    if interim and interim.get("text"):
        return {"type": "interim", "text": interim["text"]}
    return None
