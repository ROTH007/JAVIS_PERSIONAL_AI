<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import TrustBadge from './TrustBadge.vue'
import type { GovernanceAction, TrustStatus } from '../services/api'
import { useKnowledgeStore } from '../stores/knowledge'

const store = useKnowledgeStore()
const editing = ref(false)
const draft = ref('')
const reason = ref('')

const detail = computed(() => store.selected!)
watch(
  () => store.selected?.item.id,
  () => {
    editing.value = false
  },
)

// Which buttons make sense for each status (mirrors the backend's transition rules).
const ACTIONS: Record<TrustStatus, GovernanceAction[]> = {
  Pending: ['approve', 'reject', 'archive'],
  'User-provided': ['approve', 'reject', 'archive'],
  Trusted: ['revalidate', 'archive'],
  Outdated: ['revalidate', 'approve', 'reject', 'archive'],
  Rejected: ['restore', 'archive'],
  Archived: ['restore'],
}
const actions = computed(() => [...new Set(ACTIONS[detail.value.item.trust_status])])

function startEdit(): void {
  draft.value = detail.value.content
  reason.value = ''
  editing.value = true
}

async function saveEdit(): Promise<void> {
  await store.edit(detail.value.item.id, { content: draft.value, reason: reason.value || undefined })
  editing.value = false
}

const fmt = (iso: string | null) => (iso ? new Date(iso).toLocaleString() : '—')
</script>

<template>
  <aside class="flex w-[28rem] shrink-0 flex-col border-l border-surface-line bg-surface-raised/90" data-test="kb-detail">
    <header class="flex items-start justify-between gap-3 border-b border-surface-line p-5">
      <div>
        <h2 class="text-lg font-semibold text-slate-100">{{ detail.item.title }}</h2>
        <div class="mt-2 flex items-center gap-2 text-xs text-slate-500">
          <TrustBadge :status="detail.item.trust_status" :access="detail.item.access_level" />
          {{ detail.item.category }} · v{{ detail.item.current_version }}
        </div>
      </div>
      <button class="text-slate-400 hover:text-slate-100" @click="store.close()">✕</button>
    </header>

    <div class="flex-1 space-y-6 overflow-y-auto p-5 text-sm">
      <p v-if="detail.item.conflict_with" class="rounded border border-amber-800 bg-amber-950/40 p-2 text-amber-300">
        This contradicts a Trusted record.
        <button class="underline" @click="store.open(detail.item.conflict_with!)">Compare</button>
      </p>

      <div v-if="!editing">
        <p class="whitespace-pre-wrap text-slate-200">{{ detail.content }}</p>
        <button class="mt-2 text-xs text-accent" @click="startEdit">Edit (creates a new version)</button>
      </div>
      <form v-else class="space-y-2" @submit.prevent="saveEdit">
        <textarea v-model="draft" rows="8" class="w-full rounded border border-surface-line bg-surface p-2" />
        <input v-model="reason" placeholder="Why the change? (optional)" class="w-full rounded border border-surface-line bg-surface p-2" />
        <div class="flex gap-2">
          <button class="rounded bg-accent px-3 py-1 text-surface">Save version</button>
          <button type="button" class="text-slate-400" @click="editing = false">Cancel</button>
        </div>
      </form>

      <div class="flex flex-wrap gap-2">
        <button
          v-for="a in actions"
          :key="a"
          class="rounded-md border border-surface-line px-3 py-1 capitalize text-slate-200 hover:border-accent"
          :data-test="`act-${a}`"
          @click="store.act(detail.item.id, a)"
        >
          {{ a }}
        </button>
      </div>

      <dl class="grid grid-cols-[8rem_1fr] gap-y-1 text-xs">
        <dt class="text-slate-500">Source</dt>
        <dd class="text-slate-300">{{ detail.source?.type }}<span v-if="detail.source?.uri"> · {{ detail.source.uri }}</span></dd>
        <dt class="text-slate-500">Last verified</dt>
        <dd class="text-slate-300">{{ fmt(detail.item.last_verified_at) }}</dd>
        <dt class="text-slate-500">Revalidate after</dt>
        <dd class="text-slate-300">{{ fmt(detail.item.revalidate_after) }}</dd>
      </dl>

      <section>
        <h3 class="mb-2 text-xs uppercase tracking-wide text-slate-500">Trust history</h3>
        <ol class="space-y-1 text-xs">
          <li v-for="v in store.history" :key="v.id" class="text-slate-400">
            {{ fmt(v.created_at) }} · <span class="text-slate-200">{{ v.method }}</span> by {{ v.actor }}:
            {{ v.old_status ?? '∅' }} → <span class="text-slate-200">{{ v.new_status }}</span>
          </li>
        </ol>
      </section>

      <section>
        <h3 class="mb-2 text-xs uppercase tracking-wide text-slate-500">Versions</h3>
        <details v-for="v in [...store.versions].reverse()" :key="v.id" class="mb-1 text-xs">
          <summary class="cursor-pointer text-slate-300">
            v{{ v.version_no }} · {{ v.changed_by }} · {{ fmt(v.created_at) }}<span v-if="v.change_reason"> · {{ v.change_reason }}</span>
          </summary>
          <p class="mt-1 whitespace-pre-wrap rounded bg-surface p-2 text-slate-400">{{ v.content }}</p>
        </details>
      </section>
    </div>
  </aside>
</template>
