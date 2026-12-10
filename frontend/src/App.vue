<script setup lang="ts">
import { watch } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from './components/AppShell.vue'
import WakeScreen from './components/WakeScreen.vue'
import { useWakeStore } from './stores/wake'

const router = useRouter()
/** In memory only, so the wake screen returns when the page is reloaded. */
const wake = useWakeStore()

// Waking always opens on the dashboard. The route changes while the ring still covers
// the page, so no other page flashes up first.
watch(
  () => wake.phase,
  (phase) => {
    if (phase !== 'asleep') void router.replace('/')
  },
)
</script>

<template>
  <Transition name="wake" mode="out-in">
    <AppShell v-if="wake.phase === 'awake'" key="app" />
    <WakeScreen v-else key="wake" />
  </Transition>
</template>

<style>
/* The ring rushes towards the viewer and fades; the dashboard settles in behind it. */
.wake-leave-active {
  transition:
    opacity 450ms ease-in,
    transform 450ms ease-in,
    filter 450ms ease-in;
}
.wake-leave-to {
  opacity: 0;
  transform: scale(1.35);
  filter: blur(6px);
}
.wake-enter-active {
  transition:
    opacity 550ms ease-out,
    transform 550ms ease-out;
}
.wake-enter-from {
  opacity: 0;
  transform: scale(0.94);
}
@media (prefers-reduced-motion: reduce) {
  .wake-leave-to,
  .wake-enter-from {
    transform: none;
    filter: none;
  }
}
</style>
