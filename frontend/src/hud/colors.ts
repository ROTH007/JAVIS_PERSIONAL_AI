/** The colour a reading glows in: cyan normally, amber from 80%, red from 92%. */
export function levelColor(value: number | null): string {
  if (value === null) return '#38bdf8'
  if (value >= 92) return '#f87171'
  return value >= 80 ? '#fbbf24' : '#38bdf8'
}
