// Minimal translation helper. Add km.json (Khmer) later and switch on the user's setting.
import en from './en.json'

type Key = keyof typeof en
const messages: Record<string, Record<string, string>> = { en }
let locale = 'en'

export function setLocale(next: string): void {
  if (messages[next]) locale = next
}

export function t(key: Key, params: Record<string, string> = {}): string {
  const template = messages[locale]?.[key] ?? en[key] ?? key
  return template.replace(/\{(\w+)\}/g, (_, name: string) => params[name] ?? `{${name}}`)
}
