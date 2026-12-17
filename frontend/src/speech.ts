interface Recognition {
  interimResults: boolean;
  continuous: boolean;
  lang: string;
  start(): void;
  stop(): void;
  abort(): void;
  onresult:
    | ((e: {
        results: ArrayLike<{ isFinal: boolean; 0: { transcript: string; confidence?:number } }>;
      }) => void)
    | null;
  onspeechend: (() => void) | null;
  onstart: (() => void) | null;
  onend: (() => void) | null;
  onerror: ((e: { error: string }) => void) | null;
}
const engine = window as Window & {
  SpeechRecognition?: new () => Recognition;
  webkitSpeechRecognition?: new () => Recognition;
};
export const BrowserRecognizer =
  engine.SpeechRecognition || engine.webkitSpeechRecognition;
export interface Capture {
  end(): void;
  cancel(): void;
}
interface Events {
  speechEnd(): void;
  ready(): void;
  activity(level: number): void;
  text(value: string): void;
  done(value: string): void;
  fail(message: string): void;
}
export function capture(cloud: boolean, events: Events): Capture {
  let active = true,
    committed = "",
    interim = "";
  function finish() {
    if (active) {
      active = false;
      events.done(committed.trim());
    }
  }
  function fail(reason: string) {
    if (active) {
      active = false;
      events.fail(reason);
    }
  }
  if (!cloud && BrowserRecognizer) {
    const rec = new BrowserRecognizer();
    rec.interimResults = true;
    rec.continuous = true;
    rec.lang = "en-US";
    rec.onresult = (e) => {
      const results = Array.from(e.results);
      const uncertain=results.find(r=>r.isFinal && typeof r[0].confidence==="number" && r[0].confidence>0 && r[0].confidence<0.45);
      if(uncertain && active){
        events.text(results.map(r=>r[0].transcript).join(" "));
        fail("Recognition was uncertain. Please repeat or edit the draft.");
        rec.abort();
        return;
      }
      committed = results
        .filter((r) => r.isFinal)
        .map((r) => r[0].transcript)
        .join(" ");
      if (active) events.text(results.map((r) => r[0].transcript).join(" "));
    };
    rec.onerror = (e) => fail("Browser recognition: " + e.error);
    rec.onend = finish;
    rec.onspeechend = () => { if(active) events.speechEnd() };
    rec.onstart = () => { if(active) events.ready() };
    rec.start();
    return {
      end: () => rec.stop(),
      cancel: () => {
        active = false;
        rec.abort();
      },
    };
  }
  if (!cloud) throw Error("Live browser recognition is unavailable.");
  const socket = new WebSocket("ws://" + location.host + "/api/voice/live");
  let stream: MediaStream | undefined,
    ctx: AudioContext | undefined,
    node: AudioWorkletNode | undefined,
    ending = false;
  function release() {
    stream?.getTracks().forEach((t) => t.stop());
    if (ctx && ctx.state !== "closed") void ctx.close();
  }
  function end() {
    if (ending) return;
    ending = true;
    if (node && ctx?.state === "running") {
      node.port.postMessage("flush");
      return;
    }
    finishAudio();
  }
  function finishAudio() {
    release();
    if (socket.readyState === 1) socket.send("end");
    else socket.close();
  }
  socket.onmessage = async (e) => {
    if (!active) return;
    const m = JSON.parse(e.data);
    if (m.type === "ready") {
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
        });
        if (!active || ending) {
          release();
          return;
        }
        ctx = new AudioContext({ sampleRate: 16000 });
        await ctx.audioWorklet.addModule("/pcm.js");
        if (!active || ending) return;
        node = new AudioWorkletNode(ctx, "mono-capture");
        ctx.createMediaStreamSource(stream).connect(node);
        node.connect(ctx.destination);
        node.port.onmessage = (e) => {
          if (e.data === "flushed") {
            finishAudio();
            return;
          }
          const frame = new Int16Array(e.data);
          let energy = 0;
          for (const sample of frame) energy += (sample / 32768) ** 2;
          if (!ending && active) {
            const rms=Math.sqrt(energy/frame.length);
            if(rms>.012) events.speechEnd();
            events.activity(rms);
          }
          if (socket.bufferedAmount > 64000) {
            fail("Audio connection overloaded.");
            release();
            socket.close();
          } else if (active && socket.readyState === 1) socket.send(e.data);
        };
        await ctx.resume();
        if(active && !ending) events.ready();
      } catch {
        fail("Microphone setup failed. Check browser permission.");
        release();
        socket.close();
      }
    } else if (m.type === "interim" || m.type === "final") {
      if (m.type === "final") {
        committed = [committed, m.text].filter(Boolean).join(" ");
        interim = "";
      } else interim = m.text;
      events.text([committed, interim].filter(Boolean).join(" "));
    } else if (m.type === "error") {
      fail(m.message);
      release();
      socket.close();
    }
  };
  socket.onerror = () => fail("Live transcription connection failed.");
  socket.onclose = (event) => {
    release();
    if (ending && event.wasClean && !interim) finish();
    else if (ending && interim) fail("Final transcription did not arrive. Review the draft before sending.");
    else fail("Transcription disconnected. Review your draft.");
  };
  return {
    end,
    cancel: () => {
      active = false;
      release();
      socket.close();
    },
  };
}
