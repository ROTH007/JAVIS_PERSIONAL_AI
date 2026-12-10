<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useProvidersStore } from '../stores/providers'

const store = useProvidersStore()
onMounted(() => store.refresh())

const online = computed(() =>
  (store.data?.providers ?? []).filter((p) => p.health?.available).map((p) => p.name),
)
</script>

<template>
  <div class="text-xs" data-test="provider-badge">
    <div class="flex items-center gap-2">
      <span
        class="h-2 w-2 rounded-full"
        :class="online.length ? 'bg-accent shadow-[0_0_8px] shadow-accent' : 'bg-red-500'"
      />
      <span v-if="store.error" class="text-red-400">backend offline</span>
      <span v-else-if="online.length" class="text-slate-300">{{ online.join(', ') }} online</span>
      <span v-else class="text-slate-400">no provider online</span>
    </div>
    <div v-if="store.data?.override" class="mt-1 text-amber-400">override: {{ store.data.override }}</div>
  </div>
</template>
