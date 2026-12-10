/** Cuts a reply that is still arriving into pieces that can be spoken straight away. */

const SENTENCE_END = /[.!?](?=\s)(?<!\be\.g\.)(?<!\bi\.e\.)|\n/g
const CLAUSE_END = /[,;:](?=\s)/g
/** The opening piece may stop at a comma once it is at least this long, to start sooner. */
const FIRST_CLAUSE_MIN = 25
const MAX_PIECE = 220

function cutPoint(text: string, first: boolean): number {
  let end = 0
  for (const match of text.matchAll(SENTENCE_END)) {
    // "1." or a blank line is not worth saying on its own: keep going.
    if (/\p{L}/u.test(text.slice(0, match.index))) {
      end = match.index + 1
      break
    }
  }
  if (first) {
    for (const match of text.matchAll(CLAUSE_END)) {
      if (end && match.index >= end) break
      if (match.index + 1 >= FIRST_CLAUSE_MIN) return match.index + 1
    }
  }
  if (end && end <= MAX_PIECE) return end
  if (text.length <= MAX_PIECE) return 0
  // Very long run: break at the last space that fits.
  const space = text.lastIndexOf(' ', MAX_PIECE)
  return space > 0 ? space + 1 : MAX_PIECE
}

/**
 * Returns the finished pieces and what is left over. With `final`, nothing is left over.
 * `first` says no piece of this reply has been taken yet.
 */
export function takePieces(buffer: string, first: boolean, final = false): [string[], string] {
  const pieces: string[] = []
  let rest = buffer
  for (;;) {
    // A code block is only cut once it is complete, so the voice never reads code aloud.
    const fences = [...rest.matchAll(/```/g)]
    const open = fences.length % 2 ? fences.at(-1)!.index : rest.length
    const cut = cutPoint(rest.slice(0, open), first && !pieces.length)
    if (!cut) break
    const complete = [...rest.slice(0, cut).matchAll(/```/g)].length % 2 === 0
    const end = complete ? cut : fences[1]!.index + 3
    const piece = rest.slice(0, end).trim()
    if (piece) pieces.push(piece)
    rest = rest.slice(end)
  }
  if (final && rest.trim()) {
    pieces.push(rest.trim())
    rest = ''
  }
  return [pieces, rest]
}
