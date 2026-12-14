"""Gemini Live voice session with local document-tool execution."""
import asyncio
import json
import os
import sys

import websockets

from .config import cloud_authorized
from .voice_grounding import search_documents
from .voice_protocol import parse_voice_message, voice_setup


GOOGLE_WS = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
MODELS = ("gemini-4-live", "gemini-3.8-live")


class LiveVoiceSession:
    def __init__(self, browser, hints):
        self.browser = browser
        self.hints = hints
        self.google = None
        self.task = None

    async def _send_browser(self, payload):
        await self.browser.send(json.dumps(payload, ensure_ascii=False))

    async def start(self):
        key = os.getenv("GEMINI_API_KEY")
        if not cloud_authorized():
            await self._send_browser({
                "type": "error",
                "message": "Cloud voice is disabled by the authorization setting.",
            })
            return
        if not key:
            await self._send_browser({
                "type": "error",
                "message": "GEMINI_API_KEY missing. Typed chat still works.",
            })
            return
        for model in MODELS:
            try:
                url = f"{GOOGLE_WS}?key={key}"
                self.google = await websockets.connect(url, proxy=None)
                await self.google.send(json.dumps(voice_setup(model, self.hints)))
                setup = parse_voice_message(await self.google.recv())
                if any(event["type"] == "setup_complete" for event in setup):
                    await self._send_browser({"type": "ready", "model": model})
                    self.task = asyncio.create_task(self._receive())
                    return
                await self.google.close()
            except Exception as exc:
                print(f"Live voice setup failed ({model}): {type(exc).__name__}", file=sys.stderr)
                if self.google:
                    await self.google.close()
                self.google = None
        await self._send_browser({
            "type": "error",
            "message": "Cloud voice unavailable. Typed chat still works.",
        })

    async def send_audio(self, data):
        if self.google:
            await self.google.send(json.dumps({
                "realtimeInput": {
                    "audio": {
                        "data": data,
                        "mimeType": "audio/pcm;rate=16000",
                    }
                }
            }))

    async def end(self):
        if self.task:
            self.task.cancel()
        if self.google:
            await self.google.close()
        self.google = None

    async def _receive(self):
        try:
            async for raw in self.google:
                for event in parse_voice_message(raw):
                    if event["type"] == "tool_call":
                        await self._handle_tool_calls(event["calls"])
                    else:
                        await self._send_browser(event)
        except websockets.exceptions.ConnectionClosed:
            await self._send_browser({
                "type": "error",
                "message": "Connection lost. Typed chat still works.",
            })

    async def _handle_tool_calls(self, calls):
        responses = []
        for call in calls:
            if call.get("name") != "search_documents":
                result = {"error": "Unknown tool"}
            else:
                query = call.get("args", {}).get("query", "")
                result = await asyncio.to_thread(search_documents, query)
            responses.append({
                "name": call.get("name"),
                "id": call.get("id"),
                "response": {"result": result},
            })
        await self.google.send(json.dumps({"toolResponse": {"functionResponses": responses}}))
