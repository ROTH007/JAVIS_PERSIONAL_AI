import en from './en.json'

export type MessageKey = keyof typeof en

/** Single-locale for now; add km.json and a locale switch here later. */
export function t(key: MessageKey, params: Record<string, string> = {}): string {
  const values: Record<string, string> = { name: __APP_NAME__, ...params }
  return en[key].replace(/\{(\w+)\}/g, (whole, key: string) => values[key] ?? whole)
}
