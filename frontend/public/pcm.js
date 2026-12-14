class MonoCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.frame = new DataView(new ArrayBuffer(3200));
    this.offset = 0;
    this.finished = false;
    this.port.onmessage = () => {
      this.finished = true;
      if (this.offset)
        this.port.postMessage(this.frame.buffer.slice(0, this.offset));
      this.port.postMessage("flushed");
    };
  }
  process(inputs) {
    if (this.finished) return false;
    for (const sample of inputs[0]?.[0] || []) {
      this.frame.setInt16(
        this.offset,
        Math.max(-1, Math.min(1, sample)) * 32767,
        true,
      );
      this.offset += 2;
      if (this.offset === this.frame.byteLength) {
        this.port.postMessage(this.frame.buffer, [this.frame.buffer]);
        this.frame = new DataView(new ArrayBuffer(3200));
        this.offset = 0;
      }
    }
    return true;
  }
}
registerProcessor("mono-capture", MonoCapture);
