<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from './components/AppShell.vue'
import WakeScreen from './components/WakeScreen.vue'

const router = useRouter()
/** Kept in memory only, so the wake screen returns when the page is reloaded. */
const awake = ref(false)

function wake() {
  awake.value = true
  // Opening the site lands on the chat; a link to a particular page is left alone.
  if (router.currentRoute.value.path === '/') void router.replace('/chat')
}
</script>

<template>
  <AppShell v-if="awake" />
  <WakeScreen v-else @awake="wake" />
</template>
