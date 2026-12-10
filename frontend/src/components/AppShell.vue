<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'

import { t, type MessageKey } from '../i18n'

const nav: { to: string; label: MessageKey }[] = [
  { to: '/', label: 'nav.chat' },
  { to: '/knowledge', label: 'nav.knowledge' },
  { to: '/approvals', label: 'nav.approvals' },
  { to: '/status', label: 'nav.status' },
  { to: '/settings', label: 'nav.settings' },
]
</script>

<template>
  <div class="flex h-full">
    <aside class="flex w-52 shrink-0 flex-col border-r border-surface-line bg-surface-raised p-4">
      <h1 class="text-xl font-semibold tracking-[0.3em] text-accent">{{ t('app.name') }}</h1>
      <p class="mb-6 text-xs text-slate-500">{{ t('app.tagline') }}</p>
      <nav class="flex flex-col gap-1">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="rounded px-3 py-2 text-sm text-slate-400 hover:bg-surface hover:text-slate-100"
          exact-active-class="bg-surface !text-accent"
        >
          {{ t(item.label) }}
        </RouterLink>
      </nav>
    </aside>
    <main class="min-w-0 flex-1 overflow-y-auto p-6">
      <RouterView />
    </main>
  </div>
</template>
