/**
 * Spots two claps in quick succession from loudness alone. No speech recognition.
 *
 * A clap is sudden, loud, bright (lots of high frequencies) and gone almost at once.
 * Speech, music and thuds fail at least one of those tests.
 */

export interface Frame {
  /** Seconds, from the audio clock. */
  time: number
  peak: number
  rms: number
  brightness: number
}

export const CLAP = {
  minPeak: 0.2,
  minRms: 0.04,
  /** Times louder than the room's usual noise. */
  overFloor: 5,
  /** Times louder than a moment before. */
  rise: 3,
  minBrightness: 0.18,
  /** It must fall to this share of its loudest within `maxLength`. */
  decayTo: 0.25,
  maxLength: 0.2,
  /** Seconds between the two claps. */
  minGap: 0.12,
  maxGap: 1.0,
}

export type Heard = 'clap' | 'double' | null

export function createClapDetector() {
  let floor = 0.01
  let recent: [number, number] = [0, 0]
  let candidate: { start: number; loudest: number } | null = null
  let first: number | null = null

  function clapAt(time: number): Heard {
    const gap = first === null ? null : time - first
    if (gap !== null && gap >= CLAP.minGap && gap <= CLAP.maxGap) {
      first = null
      return 'double'
    }
    first = time
    return 'clap'
  }

  return function feed(frame: Frame): Heard {
    const before = Math.min(...recent)
    recent = [recent[1], frame.rms]

    if (candidate) {
      candidate.loudest = Math.max(candidate.loudest, frame.rms)
      const length = frame.time - candidate.start
      if (frame.rms <= candidate.loudest * CLAP.decayTo) {
        const { start } = candidate
        candidate = null
        return length <= CLAP.maxLength ? clapAt(start) : null
      }
      // Still loud: a voice, music or a long noise, not a clap.
      if (length > CLAP.maxLength) candidate = null
      return null
    }

    const sudden =
      frame.peak >= CLAP.minPeak &&
      frame.rms >= Math.max(CLAP.minRms, floor * CLAP.overFloor) &&
      frame.rms >= before * CLAP.rise &&
      frame.brightness >= CLAP.minBrightness
    if (sudden) candidate = { start: frame.time, loudest: frame.rms }
    else floor = floor * 0.97 + frame.rms * 0.03
    return null
  }
}
