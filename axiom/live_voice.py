"""Local microphone preview in short, bounded windows."""
from queue import Empty

import av
import numpy as np
import streamlit as st
from faster_whisper import WhisperModel
from streamlit_webrtc import WebRtcMode, webrtc_streamer

OPERATION_COMMANDS = (
    "start operation",
    "start your operation",
    "start your RAG operation",
)


def remove_operation_command(transcript):
    import re
    alternatives = "|".join(re.escape(command) for command in sorted(OPERATION_COMMANDS, key=len, reverse=True))
    match = re.search(r"\b(?:" + alternatives + r")\s*[.!?]*\s*$", transcript, re.I)
    if not match:
        return transcript.strip(), False
    return transcript[:match.start()].strip(" ,.!?"), True


@st.cache_resource
def speech_model():
    return WhisperModel("tiny.en", device="cpu", compute_type="int8", cpu_threads=2)


def live_microphone(playing=False):
    with st.spinner("Opening local speech model · first use downloads tiny.en"):
        try:
            model = speech_model()
        except Exception as exc:
            st.error(f"Speech model unavailable ({type(exc).__name__}). Reopen local microphone to retry.")
            return
    ctx = webrtc_streamer(key="local-speech", mode=WebRtcMode.SENDONLY,
                          rtc_configuration={"iceServers": []},
                          media_stream_constraints={"audio": True, "video": False},
                          audio_receiver_size=512,
                          desired_playing_state=playing)
    if not ctx.state.playing:
        st.caption("Microphone setup stays on this device. Allow microphone access in your browser, choose a connected input, then select START.")
        components = st.components.v1.html
        components("""<script>
        (async()=>{
          const parent=window.parent;
          const status=parent.document.getElementById('local-microphone-status');
          if(!status)return;
          if(!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia){
            status.textContent='This browser or page context does not support microphone capture. Open RAG Bridge at http://127.0.0.1:8501 in a current browser.';
            return;
          }
          try {
            const devices=await navigator.mediaDevices.enumerateDevices();
            if(!devices.some(device=>device.kind==='audioinput')){
              status.textContent='No microphone is available to this browser. Connect or enable a microphone, then reload this page.';
              return;
            }
            const stream=await navigator.mediaDevices.getUserMedia({audio:true});
            stream.getTracks().forEach(track=>track.stop());
            status.textContent='Microphone permission granted. Select START above to stream locally.';
          } catch(error) {
            status.textContent=error.name==='NotAllowedError'
              ? 'Microphone access was denied. Allow it for 127.0.0.1 in browser site settings, then reload.'
              : error.name==='NotFoundError' || error.name==='DevicesNotFoundError'
              ? 'No microphone is connected or enabled. Connect or enable one, then reload.'
              : 'Microphone setup failed ('+error.name+'). Check browser site settings and the selected input.';
          }
        })();
        </script><div id="local-microphone-status" role="status" style="color:#d8e6f7;font:14px system-ui"></div>""",height=52)
    state = st.session_state.setdefault("speech_window", {
        "samples": np.empty(0, dtype=np.float32), "final": "", "partial": "",
        "decoded": 0, "wave": [], "quiet": 0, "unclear": False,
    })

    @st.fragment(run_every=0.8 if ctx.state.playing else None)
    def preview():
        chunks = []
        receiver = ctx.audio_receiver
        if receiver:
            try:
                frames = receiver.get_frames(timeout=0.05)
            except Empty:
                frames = []
            resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
            for frame in frames:
                for mono in resampler.resample(frame):
                    chunks.append(mono.to_ndarray().flatten().astype(np.float32) / 32768)
        if chunks:
            incoming = np.concatenate(chunks)
            state["wave"] = incoming[::max(1,len(incoming)//160)].tolist()
            for block in chunks:
                if np.max(np.abs(block)) > 0.012:
                    state["quiet"] = 0
                else:
                    state["quiet"] += len(block)
            state["samples"] = np.concatenate([state["samples"], incoming])
        samples = state["samples"]
        finish = not ctx.state.playing or state["quiet"] >= 12000 or len(samples) >= 160000
        if len(samples) and (finish or len(samples)-state["decoded"] >= 16000):
            try:
                segments, _ = model.transcribe(samples, language="en", beam_size=1, vad_filter=True)
                segments = list(segments)
            except (RuntimeError, ValueError, OSError) as exc:
                state.update(samples=np.empty(0,dtype=np.float32),partial="",decoded=0,quiet=0)
                st.error(f"Speech decoding failed ({type(exc).__name__}). Stop and restart the microphone to retry.")
                return
            state["partial"] = " ".join(s.text.strip() for s in segments)
            if finish and any(segment.avg_logprob < -1 for segment in segments):
                state["unclear"] = True
            state["decoded"] = len(samples)
            if finish:
                state["final"] = (state["final"]+" "+state["partial"]).strip()[-2000:]
                state["final"], should_send = remove_operation_command(state["final"])
                if should_send and state["final"]:
                    st.session_state.pending_transcript = state["final"]
                    st.session_state.pending_voice_send = True
                state.update(samples=np.empty(0,dtype=np.float32),partial="",decoded=0,quiet=0)
        if state["wave"]:
            st.line_chart(state["wave"], height=90)
        st.text(state["final"])
        st.caption(state["partial"])
        if st.button("Edit finished transcript", disabled=ctx.state.playing or not state["final"]):
            st.session_state.confirm_speech = state["unclear"]
            st.session_state.pending_transcript = state["final"]
            del st.session_state["speech_window"]
            st.rerun()
    preview()
    return ctx.state.playing
