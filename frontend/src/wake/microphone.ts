/** Opens the microphone and feeds loudness frames to the clap detector, all in the page. */
import type { Frame } from './clapDetector'

export interface ClapMicrophone {
  /** Stop analysing but keep the microphone open (see below). */
  stopListening(): void
  /** Release the microphone. */
  close(): void
}

const START_TIMEOUT_MS = 1500

export async function openClapMicrophone(onFrame: (frame: Frame) => void): Promise<ClapMicrophone> {
  // The browser's clean-up filters treat a clap as noise and remove it, so they are off.
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
  })
  let context: AudioContext | null = null

  // An open microphone is what lets the browser play the greeting before any click, so
  // `stopListening` ends the analysis and `close` is only called once JAVIS has spoken.
  function stopListening() {
    void context?.close()
    context = null
  }
  function close() {
    stopListening()
    stream.getTracks().forEach((track) => track.stop())
  }

  try {
    context = new AudioContext()
    await context.audioWorklet.addModule('/clap-meter.js')
    await Promise.race([
      context.resume(),
      new Promise((resolve) => setTimeout(resolve, START_TIMEOUT_MS)),
    ])
    if (context.state !== 'running') throw new Error('audio is blocked until the page is used')
    const meter = new AudioWorkletNode(context, 'clap-meter')
    meter.port.onmessage = (event: MessageEvent<Frame>) => onFrame(event.data)
    context.createMediaStreamSource(stream).connect(meter)
    meter.connect(context.destination) // silent: the meter writes no output
  } catch (error) {
    close()
    throw error
  }
  return { stopListening, close }
}
