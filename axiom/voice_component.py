"""Streamlit wrapper for the full-screen Gemini Live voice view."""
from pathlib import Path
from streamlit.components.v1 import declare_component


_VOICE_COMPONENT = declare_component(
    "voice_view",
    path=str(Path(__file__).resolve().parent.parent / "components" / "voice"),
)


def voice_component(*, consent_accepted, hints, key=None):
    return _VOICE_COMPONENT(
        consent_accepted=consent_accepted,
        hints=hints,
        key=key,
        default=None,
    )
