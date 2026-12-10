<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import CoreHero from '../components/dashboard/CoreHero.vue'
import GaugeRing from '../components/dashboard/GaugeRing.vue'
import StatDetail, { type StatKind } from '../components/hud/StatDetail.vue'
import UsageGraph from '../components/dashboard/UsageGraph.vue'
import NavIcon from '../components/NavIcon.vue'
import { t, type MessageKey } from '../i18n'
import { useChatStore } from '../stores/chat'
import { KNOWLEDGE_LIMIT, useDashboardStore } from '../stores/dashboard'
import { useHealthStore } from '../stores/health'
import { useProvidersStore } from '../stores/providers'

/** Each check inspects every process, so sample gently and only while visible. */
const REFRESH_MS = 15_000

const router = useRouter()
const health = useHealthStore()
const providers = useProvidersStore()
const data = useDashboardStore()
const chat = useChatStore()
const command = ref('')
const openStat = ref<StatKind | null>(null)

let timer: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  void health.check()
  void providers.load()
  void data.load()
  timer = setInterval(() => {
    if (document.visibilityState === 'visible') void health.check()
  }, REFRESH_MS)
})
onUnmounted(() => clearInterval(timer))

const readings = computed(() => health.report?.readings ?? null)
const fullestDisk = computed(() =>
  [...(readings.value?.disks ?? [])].sort((a, b) => b.percent_used - a.percent_used)[0],
)
const concerns = computed(() => health.report?.findings.filter((f) => f.severity !== 'ok') ?? [])

const shownProviders = computed(() => providers.providers.filter((p) => p.name !== 'fake' || p.enabled))
const activeProvider = computed(() => providers.providers.find((p) => p.health.available))
const coreState = computed(() => {
  if (providers.error) return 'offline'
  return activeProvider.value ? 'online' : 'limited'
})

const knowledgeCount = computed(() => {
  const count = data.knowledge?.length
  if (count === undefined) return '—'
  return count >= KNOWLEDGE_LIMIT ? `${KNOWLEDGE_LIMIT}+` : String(count)
})
const trustedCount = computed(
  () => data.knowledge?.filter((k) => k.trust_status === 'Trusted').length ?? '—',
)

const activity = computed(() =>
  [
    ...(data.conversations ?? []).map((c) => ({
      id: `c-${c.id}`,
      kind: 'dashboard.activity.chat' as MessageKey,
      title: c.title,
      at: new Date(c.updated_at),
      conversation: c.id as string | null,
    })),
    ...(data.knowledge ?? []).map((k) => ({
      id: `k-${k.id}`,
      kind: 'dashboard.activity.knowledge' as MessageKey,
      title: k.title,
      at: new Date(k.updated_at),
      conversation: null,
    })),
  ]
    .sort((a, b) => b.at.getTime() - a.at.getTime())
    .slice(0, 7),
)

function openActivity(conversation: string | null) {
  if (conversation) {
    void chat.open(conversation).then(() => router.push('/chat'))
  } else {
    void router.push('/knowledge')
  }
}

/** Commands from the dashboard start a fresh conversation. */
function ask(text: string) {
  if (!text.trim() || chat.busy) return
  chat.newChat()
  void chat.send(text)
  command.value = ''
  void router.push('/chat')
}

function newChat() {
  chat.newChat()
  void router.push('/chat')
}

function checkLaptop() {
  void health.check()
  void router.push('/status')
}

const actions: { label: MessageKey; icon: string; run: () => void }[] = [
  { label: 'dashboard.action.newChat', icon: 'plus', run: newChat },
  { label: 'dashboard.action.check', icon: 'status', run: checkLaptop },
  { label: 'dashboard.action.slow', icon: 'chat', run: () => ask(t('dashboard.slowQuestion')) },
  { label: 'dashboard.action.knowledge', icon: 'knowledge', run: () => void router.push('/knowledge') },
  { label: 'dashboard.action.approvals', icon: 'approvals', run: () => void router.push('/approvals') },
  { label: 'dashboard.action.settings', icon: 'settings', run: () => void router.push('/settings') },
]
</script>

<template>
  <div class="mx-auto flex min-h-full max-w-7xl flex-col gap-4">
    <div class="grid gap-4 xl:grid-cols-12">
      <section class="panel space-y-3 p-4 xl:col-span-3" aria-labelledby="overview-title">
        <h2 id="overview-title" class="panel-title">{{ t('dashboard.overview') }}</h2>
        <div class="grid grid-cols-2 gap-3">
          <GaugeRing label="CPU" :value="readings?.cpu_percent ?? null" @open="openStat = 'cpu'" />
          <GaugeRing label="RAM" :value="readings?.memory_percent ?? null" @open="openStat = 'ram'" />
          <GaugeRing
            :label="fullestDisk ? `${t('dashboard.disk')} ${fullestDisk.mount}` : t('dashboard.disk')"
            :value="fullestDisk?.percent_used ?? null"
            @open="openStat = 'disk'"
          />
          <GaugeRing label="GPU" :value="null" :note="t('dashboard.noGpu')" @open="openStat = 'gpu'" />
        </div>
        <UsageGraph :samples="health.samples" />
        <p v-if="health.error" role="alert" class="text-xs text-red-400">{{ health.error }}</p>
        <RouterLink v-else to="/status" class="block text-xs hover:underline">
          <span v-if="!health.report" class="text-slate-500">{{ t('health.checking') }}</span>
          <span v-else-if="!concerns.length" class="text-emerald-400">{{ t('dashboard.allWell') }}</span>
          <span v-for="finding in concerns" v-else :key="finding.id" class="block text-amber-300">
            ⚠ {{ finding.title }}
          </span>
        </RouterLink>
      </section>

      <div class="xl:col-span-6">
        <CoreHero
          :state="coreState"
          :model="activeProvider?.models.main ?? null"
          :load="readings?.cpu_percent ?? null"
          :active="!openStat"
        />
      </div>

      <section class="panel space-y-3 p-4 xl:col-span-3" aria-labelledby="providers-title">
        <h2 id="providers-title" class="panel-title">{{ t('dashboard.providers') }}</h2>
        <p v-if="providers.error" role="alert" class="text-xs text-red-400">{{ providers.error }}</p>
        <div
          v-for="provider in shownProviders"
          :key="provider.name"
          class="rounded-lg border border-surface-line bg-surface/50 p-3"
          :data-provider="provider.name"
        >
          <p class="flex items-center justify-between">
            <span class="font-medium capitalize">{{ provider.name }}</span>
            <span
              class="text-xs"
              :class="provider.health.available ? 'text-emerald-400' : 'text-slate-500'"
            >
              ● {{ provider.health.available ? t('provider.available') : t('provider.unavailable') }}
            </span>
          </p>
          <p class="truncate text-xs text-slate-400">{{ provider.kind }} · {{ provider.models.main }}</p>
          <p v-if="provider.health.detail" class="text-xs text-slate-500">{{ provider.health.detail }}</p>
        </div>
        <p class="text-xs text-slate-500">
          {{ providers.cloudEnabled ? t('status.cloudOn') : t('status.cloudOff') }}
        </p>
      </section>

      <section class="panel space-y-3 p-4 xl:col-span-3" aria-labelledby="knowledge-title">
        <h2 id="knowledge-title" class="panel-title">{{ t('dashboard.knowledge') }}</h2>
        <dl class="grid grid-cols-3 gap-2 text-center">
          <div
            v-for="stat in [
              { label: 'dashboard.records' as MessageKey, value: knowledgeCount },
              { label: 'dashboard.trusted' as MessageKey, value: trustedCount },
              { label: 'dashboard.review' as MessageKey, value: data.pending ?? '—' },
            ]"
            :key="stat.label"
            class="rounded-lg bg-surface/50 p-2"
          >
            <dd class="text-2xl font-semibold text-accent" :data-stat="stat.label">{{ stat.value }}</dd>
            <dt class="text-[10px] uppercase text-slate-500">{{ t(stat.label) }}</dt>
          </div>
        </dl>
        <RouterLink to="/knowledge" class="block text-xs text-accent hover:underline">
          {{ t('dashboard.openKnowledge') }}
        </RouterLink>
        <p class="border-t border-surface-line pt-2 text-xs text-slate-500">
          {{ t('dashboard.memorySoon') }}
        </p>
      </section>

      <section class="panel p-4 xl:col-span-6" aria-labelledby="actions-title">
        <h2 id="actions-title" class="panel-title mb-3">{{ t('dashboard.actions') }}</h2>
        <div class="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <button
            v-for="action in actions"
            :key="action.label"
            type="button"
            class="flex flex-col items-center gap-2 rounded-lg border border-surface-line bg-surface/50 p-3 text-center text-xs text-slate-300 transition hover:border-accent hover:text-accent hover:shadow-[0_0_18px_rgb(14_165_233_/_0.3)]"
            :data-action="action.label"
            @click="action.run"
          >
            <NavIcon :name="action.icon" />
            {{ t(action.label) }}
          </button>
        </div>
      </section>

      <section class="panel p-4 xl:col-span-3" aria-labelledby="activity-title">
        <h2 id="activity-title" class="panel-title mb-3">{{ t('dashboard.activity') }}</h2>
        <p v-if="!activity.length" class="text-xs text-slate-500">{{ t('dashboard.noActivity') }}</p>
        <ul class="space-y-2">
          <li v-for="item in activity" :key="item.id">
            <button
              type="button"
              class="w-full border-l-2 border-surface-line pl-2 text-left hover:border-accent"
              data-testid="activity"
              @click="openActivity(item.conversation)"
            >
              <span class="block truncate text-sm">{{ item.title }}</span>
              <span class="text-[10px] text-slate-500">
                {{ t(item.kind) }} · {{ item.at.toLocaleString() }}
              </span>
            </button>
          </li>
        </ul>
      </section>
    </div>

    <form class="panel sticky bottom-0 mt-auto flex items-center gap-2 p-2" @submit.prevent="ask(command)">
      <button
        type="button"
        disabled
        class="rounded-full border border-surface-line p-2.5 text-slate-500"
        :title="t('dashboard.voiceSoon')"
        :aria-label="t('dashboard.voiceSoon')"
      >
        <NavIcon name="mic" />
      </button>
      <input
        v-model="command"
        class="min-w-0 flex-1 bg-transparent px-2 py-2 outline-none placeholder:text-slate-500"
        :placeholder="t('dashboard.command')"
        :aria-label="t('dashboard.command')"
        data-testid="command"
      />
      <button
        type="submit"
        class="rounded-full bg-accent p-2.5 text-surface hover:bg-accent-strong disabled:opacity-40"
        :disabled="!command.trim() || chat.busy"
        :aria-label="t('chat.send')"
      >
        <NavIcon name="send" />
      </button>
    </form>

    <StatDetail
      v-if="openStat"
      :stat="openStat"
      :report="health.report"
      :samples="health.samples"
      @close="openStat = null"
    />
  </div>
</template>
