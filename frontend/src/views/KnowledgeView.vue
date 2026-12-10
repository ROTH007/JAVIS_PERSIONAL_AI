<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import TrustBadge from '../components/TrustBadge.vue'
import KnowledgeDetailPanel from '../components/KnowledgeDetailPanel.vue'
import { CATEGORIES, TRUST_STATUSES, type Category, type NewKnowledge } from '../services/api'
import { useKnowledgeStore } from '../stores/knowledge'

const store = useKnowledgeStore()
const tab = ref<'library' | 'review' | 'add'>('library')

onMounted(() => Promise.all([store.refresh(), store.loadQueue()]))

const draft = ref<NewKnowledge>({ title: '', content: '', category: 'User', access_level: 'Normal' })
const uploadCategory = ref<Category>('Technical')
const notice = ref<string | null>(null)

function toggle<T>(list: T[], value: T): void {
  const i = list.indexOf(value)
  if (i === -1) list.push(value)
  else list.splice(i, 1)
}

async function submitDraft(): Promise<void> {
  const item = await store.add({ ...draft.value })
  if (item) {
    notice.value = `Saved "${item.title}" as ${item.trust_status}.`
    draft.value = { title: '', content: '', category: draft.value.category, access_level: 'Normal' }
  }
}

async function onFiles(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  if (!files.length) return
  const n = await store.upload(files, uploadCategory.value)
  if (n) notice.value = `Uploaded ${n} file(s). They wait in the review queue until you approve them.`
  input.value = ''
}

const tabs = computed(() => [
  { id: 'library' as const, label: 'Library' },
  { id: 'review' as const, label: `Review queue (${store.queue.length})` },
  { id: 'add' as const, label: 'Add' },
])

const fmt = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString() : '—')
</script>

<template>
  <section class="flex h-full min-h-0">
    <div class="flex min-w-0 flex-1 flex-col">
      <header class="border-b border-surface-line px-8 pt-6">
        <h1 class="text-2xl font-semibold text-slate-100">Knowledge Base</h1>
        <p class="mt-1 text-sm text-slate-400">
          What ARCHON knows, where it came from, and how far to trust it. Only Trusted and User-provided
          knowledge reaches the chat; Restricted never does.
        </p>
        <nav class="mt-4 flex gap-6 text-sm">
          <button
            v-for="t in tabs"
            :key="t.id"
            class="border-b-2 pb-2"
            :class="tab === t.id ? 'border-accent text-accent' : 'border-transparent text-slate-400 hover:text-slate-200'"
            :data-test="`tab-${t.id}`"
            @click="tab = t.id"
          >
            {{ t.label }}
          </button>
        </nav>
      </header>

      <p v-if="store.error" class="mx-8 mt-4 rounded border border-red-900 bg-red-950/50 px-3 py-2 text-sm text-red-300">
        {{ store.error }}
      </p>
      <p v-if="notice" class="mx-8 mt-4 rounded border border-accent-strong bg-surface-raised px-3 py-2 text-sm text-accent">
        {{ notice }}
      </p>

      <!-- Library -->
      <div v-if="tab === 'library'" class="flex-1 overflow-y-auto px-8 py-5">
        <form class="flex gap-2" @submit.prevent="store.refresh()">
          <input
            v-model="store.filters.q"
            placeholder="Search knowledge (semantic + keyword)…"
            class="flex-1 rounded-md border border-surface-line bg-surface px-3 py-2 outline-none focus:border-accent"
            data-test="kb-search"
          />
          <button class="rounded-md bg-accent px-4 py-2 font-medium text-surface">Search</button>
        </form>
        <div class="mt-3 flex flex-wrap items-center gap-2 text-xs">
          <span class="text-slate-500">Trust:</span>
          <button
            v-for="s in TRUST_STATUSES"
            :key="s"
            class="rounded-full border px-2 py-0.5"
            :class="store.filters.trust.includes(s) ? 'border-accent text-accent' : 'border-surface-line text-slate-400'"
            @click="toggle(store.filters.trust, s); store.refresh()"
          >
            {{ s }}
          </button>
          <span class="ml-3 text-slate-500">Category:</span>
          <button
            v-for="c in CATEGORIES"
            :key="c"
            class="rounded-full border px-2 py-0.5"
            :class="store.filters.category.includes(c) ? 'border-accent text-accent' : 'border-surface-line text-slate-400'"
            @click="toggle(store.filters.category, c); store.refresh()"
          >
            {{ c }}
          </button>
          <label class="ml-3 flex items-center gap-1 text-slate-400">
            <input v-model="store.filters.includeRestricted" type="checkbox" class="accent-cyan-400" @change="store.refresh()" />
            show Restricted
          </label>
        </div>

        <ul v-if="store.hits" class="mt-5 space-y-3" data-test="kb-hits">
          <li v-if="!store.hits.length" class="text-slate-400">No trusted knowledge matches. Try the Trust filters.</li>
          <li
            v-for="h in store.hits"
            :key="h.chunk_id"
            class="cursor-pointer rounded-lg border border-surface-line bg-surface-raised p-4 hover:border-accent-strong"
            @click="store.open(h.item_id)"
          >
            <div class="flex items-center justify-between gap-3">
              <span class="font-medium text-slate-100">{{ h.title }}</span>
              <TrustBadge :status="h.trust_status" :access="h.access_level" />
            </div>
            <p class="mt-2 line-clamp-3 text-sm text-slate-300">{{ h.content }}</p>
            <p class="mt-2 text-xs text-slate-500">{{ h.category }} · {{ h.source_type }} · score {{ h.score.toFixed(4) }}</p>
          </li>
        </ul>

        <table v-else class="mt-5 w-full text-left text-sm" data-test="kb-table">
          <thead class="text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th class="py-2">Title</th>
              <th>Category</th>
              <th>Trust</th>
              <th>Version</th>
              <th>Revalidate</th>
              <th>Updated</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!store.items.length">
              <td colspan="6" class="py-6 text-slate-400">Nothing here yet. Add something ARCHON should know.</td>
            </tr>
            <tr
              v-for="i in store.items"
              :key="i.id"
              class="cursor-pointer border-t border-surface-line hover:bg-surface-raised"
              @click="store.open(i.id)"
            >
              <td class="py-2 text-slate-100">
                {{ i.title }}
                <span v-if="i.conflict_with" class="ml-2 text-xs text-amber-400">conflict</span>
              </td>
              <td class="text-slate-400">{{ i.category }}</td>
              <td><TrustBadge :status="i.trust_status" :access="i.access_level" /></td>
              <td class="text-slate-400">v{{ i.current_version }}</td>
              <td class="text-slate-400">{{ fmt(i.revalidate_after) }}</td>
              <td class="text-slate-400">{{ fmt(i.updated_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Review queue -->
      <div v-else-if="tab === 'review'" class="flex-1 overflow-y-auto px-8 py-5" data-test="kb-queue">
        <p v-if="!store.queue.length" class="text-slate-400">Nothing waiting for review, sir.</p>
        <article
          v-for="i in store.queue"
          :key="i.id"
          class="mb-3 flex items-center justify-between gap-4 rounded-lg border border-surface-line bg-surface-raised p-4"
        >
          <div class="min-w-0 cursor-pointer" @click="store.open(i.id)">
            <div class="font-medium text-slate-100">{{ i.title }}</div>
            <div class="mt-1 text-xs text-slate-500">
              {{ i.category }} · added {{ fmt(i.created_at) }}
              <span v-if="i.conflict_with" class="text-amber-400"> · contradicts a Trusted record</span>
            </div>
          </div>
          <div class="flex shrink-0 gap-2">
            <button class="rounded-md bg-accent px-3 py-1 text-sm text-surface" @click="store.act(i.id, 'approve')">Approve</button>
            <button class="rounded-md border border-red-800 px-3 py-1 text-sm text-red-300" @click="store.act(i.id, 'reject')">Reject</button>
          </div>
        </article>
      </div>

      <!-- Add -->
      <div v-else class="flex-1 overflow-y-auto px-8 py-5">
        <form class="max-w-2xl space-y-3" data-test="kb-add" @submit.prevent="submitDraft">
          <input v-model="draft.title" placeholder="Title" required class="w-full rounded-md border border-surface-line bg-surface px-3 py-2 outline-none focus:border-accent" />
          <textarea v-model="draft.content" rows="8" required placeholder="What should ARCHON know?" class="w-full rounded-md border border-surface-line bg-surface px-3 py-2 outline-none focus:border-accent" />
          <div class="flex flex-wrap items-center gap-4 text-sm">
            <label class="flex items-center gap-2 text-slate-400">
              Category
              <select v-model="draft.category" class="rounded border border-surface-line bg-surface px-2 py-1 text-slate-200">
                <option v-for="c in CATEGORIES" :key="c">{{ c }}</option>
              </select>
            </label>
            <label class="flex items-center gap-2 text-slate-400">
              <input v-model="draft.access_level" type="checkbox" true-value="Restricted" false-value="Normal" class="accent-cyan-400" />
              Restricted (never sent to the cloud, hidden by default)
            </label>
          </div>
          <p class="text-xs text-slate-500">Things you add start as User-provided. Approve them to make them Trusted.</p>
          <button class="rounded-md bg-accent px-4 py-2 font-medium text-surface">Save</button>
        </form>

        <div class="mt-10 max-w-2xl rounded-lg border border-dashed border-surface-line p-5">
          <h2 class="font-medium text-slate-200">Upload documents</h2>
          <p class="mt-1 text-sm text-slate-400">Text files (.txt, .md, .rst, .csv, .json, .yaml, .py), up to 2 MB. They start as Pending.</p>
          <div class="mt-3 flex items-center gap-3 text-sm">
            <select v-model="uploadCategory" class="rounded border border-surface-line bg-surface px-2 py-1 text-slate-200">
              <option v-for="c in CATEGORIES" :key="c">{{ c }}</option>
            </select>
            <input type="file" multiple accept=".txt,.md,.markdown,.rst,.csv,.json,.yaml,.yml,.py" class="text-slate-300" @change="onFiles" />
          </div>
        </div>
      </div>
    </div>

    <KnowledgeDetailPanel v-if="store.selected" />
  </section>
</template>
