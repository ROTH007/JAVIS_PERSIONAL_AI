<script setup lang="ts">
import { t } from '../i18n'
import ProviderStatusBadge from './ProviderStatusBadge.vue'

const nav = [
  { to: '/', label: t('nav.chat'), icon: '◉' },
  { to: '/knowledge', label: t('nav.knowledge'), icon: '◇' },
  { to: '/approvals', label: t('nav.approvals'), icon: '✓' },
  { to: '/status', label: t('nav.status'), icon: '≡' },
  { to: '/settings', label: t('nav.settings'), icon: '⚙' },
]
</script>

<template>
  <div class="flex h-full">
    <aside class="flex w-56 shrink-0 flex-col border-r border-navy-700 bg-navy-900">
      <div class="px-5 py-6">
        <div class="text-xl font-semibold tracking-[0.3em] text-accent">{{ t('app.name') }}</div>
        <div class="mt-1 text-xs text-slate-400">{{ t('app.tagline') }}</div>
      </div>
      <nav class="flex-1 space-y-1 px-3">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-slate-300 hover:bg-navy-800"
          active-class="bg-navy-800 text-accent"
        >
          <span class="w-4 text-center">{{ item.icon }}</span>
          {{ item.label }}
        </RouterLink>
      </nav>
      <div class="border-t border-navy-700 p-4">
        <ProviderStatusBadge />
      </div>
    </aside>
    <main class="flex min-w-0 flex-1 flex-col">
      <slot />
    </main>
  </div>
</template>
