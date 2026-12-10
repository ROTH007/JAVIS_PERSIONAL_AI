import en from './en.json'

export type MessageKey = keyof typeof en

/** Single-locale for now; add km.json and a locale switch here later. */
export function t(key: MessageKey, params: Record<string, string> = {}): string {
  return en[key].replace(/\{(\w+)\}/g, (whole, name: string) => params[name] ?? whole)
}
