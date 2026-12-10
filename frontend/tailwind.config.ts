import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{vue,ts}'],
  theme: {
    extend: {
      colors: {
        surface: { DEFAULT: '#0b1117', raised: '#121b24', line: '#223040' },
        accent: { DEFAULT: '#22d3ee', strong: '#06b6d4' },
      },
    },
  },
} satisfies Config
