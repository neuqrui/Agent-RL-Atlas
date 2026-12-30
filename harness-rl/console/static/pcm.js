// 2 x 512 samples at 16 kHz, sent immediately. Never play the microphone back.
class MicFrames extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buf = new Int16Array(1024);
    this.i = 0;
    this.n = 0;
    this.sum = 0;
    this.pos = 0;
  }
  process(inputs) {
    const input = inputs[0]?.[0];
    if (input)
      for (const value of input) {
        this.sum += value;
        this.n++;
        this.pos += 16000;
        if (this.pos >= sampleRate) {
          this.pos -= sampleRate;
          this.buf[this.i++] = Math.round(32767 * Math.max(-1, Math.min(1, this.sum / this.n)));
          this.sum = 0;
          this.n = 0;
          if (this.i === this.buf.length) {
            this.port.postMessage(this.buf, [this.buf.buffer]);
            this.buf = new Int16Array(1024);
            this.i = 0;
          }
        }
      }
    return true;
  }
}
registerProcessor('mic-frames', MicFrames);
