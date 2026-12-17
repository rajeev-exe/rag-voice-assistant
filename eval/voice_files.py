"""Measure local batch STT for audio fixtures. No microphone, playback, or hosted inference."""
import argparse
import json
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter
from faster_whisper.audio import decode_audio
from axiom.local_speech import model, transcribe


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("files",nargs="+",type=Path)
    parser.add_argument("--repeat",type=int,default=1)
    args=parser.parse_args()
    turns=args.files*args.repeat
    if len(turns)<30:parser.error("Provide at least 30 turns including repetitions")
    model()
    times=[]
    for path in turns:
        pcm=(decode_audio(str(path),sampling_rate=16000)*32767).astype("<i2").tobytes()
        start=perf_counter()
        text=transcribe(pcm)
        times.append((perf_counter()-start)*1000)
        print(json.dumps({"turn":len(times),"stt_ms":times[-1],"characters":len(text)}))
    print(json.dumps({"turns":len(times),"unique_files":len(set(turns)),"stt_median_ms":median(times),
                      "stt_p95_ms":sorted(times)[ceil(.95*len(times))-1]}))


if __name__=="__main__":main()
