<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'

import { t, type MessageKey } from '../i18n'
import NavIcon from './NavIcon.vue'

const nav: { to: string; icon: string; label: MessageKey }[] = [
  { to: '/', icon: 'dashboard', label: 'nav.dashboard' },
  { to: '/chat', icon: 'chat', label: 'nav.chat' },
  { to: '/knowledge', icon: 'knowledge', label: 'nav.knowledge' },
  { to: '/approvals', icon: 'approvals', label: 'nav.approvals' },
  { to: '/status', icon: 'status', label: 'nav.status' },
  { to: '/settings', icon: 'settings', label: 'nav.settings' },
]
</script>

<template>
  <div class="flex h-full">
    <aside
      class="flex w-16 shrink-0 flex-col border-r border-surface-line bg-surface-raised/60 p-3 md:w-52 md:p-4"
    >
      <div class="mb-6">
        <p class="text-lg font-bold tracking-[0.3em] text-accent max-md:hidden">
          {{ t('app.name') }}
        </p>
        <p class="text-center text-lg font-bold text-accent md:hidden">A</p>
        <p class="text-xs text-slate-500 max-md:hidden">{{ t('app.tagline') }}</p>
      </div>
      <nav class="flex flex-col gap-1">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          :title="t(item.label)"
          class="flex items-center gap-3 rounded-lg border border-transparent px-2.5 py-2 text-sm text-slate-400 hover:bg-surface-raised hover:text-slate-100"
          exact-active-class="!border-surface-line bg-surface-raised !text-accent shadow-[0_0_16px_rgb(14_165_233_/_0.25)]"
        >
          <NavIcon :name="item.icon" />
          <span class="max-md:sr-only">{{ t(item.label) }}</span>
        </RouterLink>
      </nav>
    </aside>
    <main class="min-w-0 flex-1 overflow-y-auto p-4 md:p-6">
      <RouterView />
    </main>
  </div>
</template>
