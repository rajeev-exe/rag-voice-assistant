"""Optional rolling CPU transcription. Activated explicitly using cached tiny.en weights."""
import asyncio
from functools import lru_cache
from threading import Lock
import numpy as np

lock = Lock()


@lru_cache(maxsize=1)
def model():
    from faster_whisper import WhisperModel
    return WhisperModel("tiny.en",device="cpu",compute_type="int8",cpu_threads=2,local_files_only=True)


def transcribe(pcm):
    with lock:
        audio=np.frombuffer(pcm,dtype="<i2").astype(np.float32)/32768
        segments,_=model().transcribe(audio,language="en",beam_size=1,condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segments).strip()


async def relay(ws):
    await asyncio.to_thread(model)
    await ws.send_json({"type":"ready"})
    audio=bytearray()
    last=0
    while len(audio)<32000*30:
        packet=await asyncio.wait_for(ws.receive(),30)
        if packet["type"]=="websocket.disconnect":return
        if packet.get("text")=="end":
            text=await asyncio.to_thread(transcribe,bytes(audio)) if audio else ""
            await ws.send_json({"type":"final","text":text})
            return
        frame=packet.get("bytes")
        if not frame or len(frame)>4096 or len(frame)%2:raise ValueError("Invalid frame")
        audio.extend(frame)
        if len(audio)-last>=32000:
            last=len(audio)
            text=await asyncio.to_thread(transcribe,bytes(audio))
            await ws.send_json({"type":"interim","text":text})
    raise ValueError("Local turn exceeds thirty seconds")
