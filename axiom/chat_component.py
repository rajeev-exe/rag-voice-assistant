"""Streamlit wrapper for the local chat composer frontend."""
from pathlib import Path
from streamlit.components.v1 import declare_component


_CHAT_COMPONENT = declare_component(
    "chat_composer",
    path=str(Path(__file__).resolve().parent.parent / "components" / "chat"),
)


def chat_composer(*, documents, hints, profile, read_only=False, key=None):
    return _CHAT_COMPONENT(
        documents=documents,
        hints=hints,
        profile=profile,
        read_only=read_only,
        key=key,
        default=None,
    )
