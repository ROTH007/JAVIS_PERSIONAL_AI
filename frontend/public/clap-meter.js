// Runs on the audio thread. Reduces the microphone to three numbers about every 11 ms;
// no audio leaves this processor, and nothing is recorded.
const FRAME_SAMPLES = 512

class ClapMeter extends AudioWorkletProcessor {
  constructor() {
    super()
    this.previous = 0
    this.reset()
  }

  reset() {
    this.count = 0
    this.peak = 0
    this.power = 0
    this.change = 0
  }

  process(inputs) {
    const samples = inputs[0]?.[0]
    if (!samples) return true
    for (const sample of samples) {
      this.peak = Math.max(this.peak, Math.abs(sample))
      this.power += sample * sample
      this.change += (sample - this.previous) ** 2
      this.previous = sample
      this.count += 1
    }
    if (this.count >= FRAME_SAMPLES) {
      const rms = Math.sqrt(this.power / this.count)
      // brightness: how fast the wave moves compared with how loud it is (high for claps).
      const brightness = rms > 0 ? Math.sqrt(this.change / this.count) / rms : 0
      // eslint-disable-next-line no-undef
      this.port.postMessage({ time: currentTime, peak: this.peak, rms, brightness })
      this.reset()
    }
    return true
  }
}

registerProcessor('clap-meter', ClapMeter)
