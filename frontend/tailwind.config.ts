import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{vue,ts}'],
  theme: {
    extend: {
      colors: {
        surface: { DEFAULT: '#050b19', raised: '#0a1630', line: '#1c3560' },
        accent: { DEFAULT: '#38bdf8', strong: '#0ea5e9' },
        glow: '#6366f1',
      },
    },
  },
} satisfies Config
