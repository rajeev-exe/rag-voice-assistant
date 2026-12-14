"""Local WebSocket relay for Gemini Live dictation and faster-whisper fallback."""
import argparse
import asyncio
import base64
import json
import os
from pathlib import Path

import numpy as np
import websockets
from faster_whisper import WhisperModel

from .config import cloud_authorized, load_env
from .dictation import cloud_setup, parse_cloud_message
from .voice_live import LiveVoiceSession


GOOGLE_WS = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"


class LocalTranscriber:
    def __init__(self):
        self.model = WhisperModel("tiny.en", device="cpu", compute_type="int8", cpu_threads=2)
        self.samples = np.empty(0, dtype=np.float32)

    def add(self, pcm):
        values = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
        self.samples = np.concatenate([self.samples, values])
        if len(self.samples) >= 16000:
            text = self._transcribe(self.samples)
            self.samples = np.empty(0, dtype=np.float32)
            return text
        return ""

    def finish(self):
        text = self._transcribe(self.samples)
        self.samples = np.empty(0, dtype=np.float32)
        return text

    def _transcribe(self, samples):
        if not len(samples):
            return ""
        segments, _ = self.model.transcribe(samples, language="en", beam_size=1, vad_filter=True)
        return " ".join(segment.text.strip() for segment in segments).strip()


async def _send_json(websocket, payload):
    await websocket.send(json.dumps(payload, ensure_ascii=False))


async def _receive_google(websocket, google):
    try:
        async for raw in google:
            event = parse_cloud_message(raw)
            if event:
                await _send_json(websocket, event)
    except websockets.exceptions.ConnectionClosed:
        await _send_json(websocket, {
            "type": "error",
            "message": "Connection lost. Typed chat still works.",
        })


async def relay(websocket):
    google = None
    google_task = None
    local = None
    voice = None
    try:
        async for raw in websocket:
            message = json.loads(raw)
            action = message.get("action")
            if action == "start":
                key = os.getenv("GEMINI_API_KEY")
                if key and cloud_authorized():
                    try:
                        url = f"{GOOGLE_WS}?key={key}"
                        google = await websockets.connect(url, proxy=None)
                        await google.send(json.dumps(cloud_setup(message.get("hints", []))))
                        await _send_json(websocket, {"type": "ready", "mode": "cloud"})
                        google_task = asyncio.create_task(_receive_google(websocket, google))
                    except Exception:
                        await _send_json(websocket, {
                            "type": "error",
                            "message": "Cloud dictation unavailable. Typed chat still works.",
                        })
                else:
                    try:
                        local = LocalTranscriber()
                        message = ("GEMINI_API_KEY missing. Using local speech."
                                   if not key else "Cloud dictation disabled. Using local speech.")
                        await _send_json(websocket, {
                            "type": "fallback",
                            "message": message,
                        })
                        await _send_json(websocket, {"type": "ready", "mode": "local"})
                    except Exception:
                        await _send_json(websocket, {
                            "type": "error",
                            "message": "Local speech unavailable. Typed chat still works.",
                        })
            elif action == "voice_start":
                voice = LiveVoiceSession(websocket, message.get("hints", []))
                await voice.start()
            elif action == "audio":
                data = base64.b64decode(message.get("data", ""))
                if voice:
                    await voice.send_audio(base64.b64encode(data).decode("ascii"))
                elif google:
                    await google.send(json.dumps({
                        "realtimeInput": {
                            "audio": {
                                "data": base64.b64encode(data).decode("ascii"),
                                "mimeType": "audio/pcm;rate=16000",
                            }
                        }
                    }))
                elif local:
                    text = local.add(data)
                    if text:
                        await _send_json(websocket, {"type": "interim", "text": text})
            elif action == "stop":
                if google:
                    await google.send(json.dumps({"realtimeInput": {"audioStreamEnd": True}}))
                elif local:
                    text = local.finish()
                    await _send_json(websocket, {"type": "final", "text": text})
                    await websocket.close()
                    break
            elif action == "end" and voice:
                await voice.end()
                await websocket.close()
                break
    except (json.JSONDecodeError, ValueError, KeyError):
        await _send_json(websocket, {"type": "error", "message": "Invalid dictation request."})
    finally:
        if google_task:
            google_task.cancel()
        if google:
            await google.close()
        if voice:
            await voice.end()


async def serve(port):
    async with websockets.serve(relay, "127.0.0.1", port, max_size=2 * 1024 * 1024):
        await asyncio.Future()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8502)
    args = parser.parse_args()
    load_env(Path(".env"))
    asyncio.run(serve(args.port))


if __name__ == "__main__":
    main()
