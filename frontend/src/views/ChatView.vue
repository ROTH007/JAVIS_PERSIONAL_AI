<script setup lang="ts">
import { onMounted, ref } from 'vue'

import MicButton from '../components/MicButton.vue'
import NavIcon from '../components/NavIcon.vue'
import { t } from '../i18n'
import { useChatStore } from '../stores/chat'
import { useVoiceStore } from '../stores/voice'

const chat = useChatStore()
const voice = useVoiceStore()
const draft = ref('')
onMounted(chat.load)

function remove(id: string) {
  if (window.confirm(t('chat.confirmDelete'))) void chat.remove(id)
}

function submit() {
  if (chat.busy) return
  const text = draft.value
  draft.value = ''
  void chat.send(text)
}
</script>

<template>
  <div class="mx-auto flex h-full max-w-5xl gap-6">
    <aside class="flex w-48 shrink-0 flex-col gap-2" :aria-label="t('chat.history')">
      <button
        type="button"
        :disabled="chat.busy"
        class="rounded-lg border border-accent/50 px-3 py-2 text-sm text-accent hover:bg-surface-raised disabled:opacity-40"
        data-testid="new-chat"
        @click="chat.newChat"
      >
        {{ t('chat.new') }}
      </button>
      <ul class="flex-1 space-y-1 overflow-y-auto">
        <li
          v-for="item in chat.conversations"
          :key="item.id"
          class="group flex items-center rounded text-sm hover:bg-surface-raised"
          :class="item.id === chat.currentId ? 'bg-surface-raised text-accent' : 'text-slate-400'"
        >
          <button
            type="button"
            :disabled="chat.busy"
            class="min-w-0 flex-1 truncate px-2 py-1.5 text-left"
            :title="item.title"
            data-testid="conversation"
            @click="chat.open(item.id)"
          >
            {{ item.title }}
          </button>
          <button
            type="button"
            :disabled="chat.busy"
            class="px-2 text-slate-500 opacity-0 group-hover:opacity-100 hover:text-red-400 focus:opacity-100"
            :aria-label="`${t('chat.delete')}: ${item.title}`"
            :title="t('chat.delete')"
            @click="remove(item.id)"
          >
            ×
          </button>
        </li>
      </ul>
    </aside>
    <section class="flex min-w-0 flex-1 flex-col gap-4">
    <ol class="flex-1 space-y-3 overflow-y-auto" aria-live="polite">
      <li v-if="!chat.messages.length" class="text-slate-500">{{ t('chat.empty') }}</li>
      <li
        v-for="(message, i) in chat.messages"
        :key="i"
        class="rounded-xl border border-surface-line p-3"
        :class="message.role === 'user' ? 'ml-12 border-accent/40 bg-accent/10' : 'panel mr-12'"
        :data-role="message.role"
      >
        <p class="mb-1 text-xs text-accent">
          {{ message.role === 'user' ? t('chat.you') : t('app.name') }}
        </p>
        <p v-if="message.content" class="whitespace-pre-wrap">{{ message.content }}</p>
        <p v-else class="animate-pulse text-slate-500">{{ t('chat.thinking') }}</p>
        <p v-if="message.sources?.length" class="mt-2 text-xs text-accent" data-testid="sources">
          {{ t('chat.sources') }} {{ message.sources.map((s) => s.title).join(', ') }}
        </p>
      </li>
    </ol>
    <p v-if="chat.error" role="alert" class="text-sm text-red-400">
      {{ t('chat.error') }} {{ chat.error }}
    </p>
    <p v-if="voice.error" role="alert" class="text-sm text-amber-400">
      {{ t('voice.speakFailed') }} {{ voice.error }}
    </p>
    <form class="flex items-center gap-2" @submit.prevent="submit">
      <MicButton :disabled="chat.busy" @text="chat.send" />
      <input
        v-model="draft"
        :placeholder="t('chat.placeholder')"
        :aria-label="t('chat.placeholder')"
        class="min-w-0 flex-1 rounded-lg border border-surface-line bg-surface-raised px-3 py-2 outline-none focus:border-accent"
      />
      <button
        type="button"
        class="rounded-full border border-surface-line p-2.5 hover:bg-surface-raised"
        :class="voice.muted ? 'text-slate-500' : 'text-accent'"
        :title="voice.muted ? t('voice.unmute') : t('voice.mute')"
        :aria-label="t('voice.mute')"
        :aria-pressed="voice.muted"
        data-testid="mute"
        @click="voice.toggleMute"
      >
        <NavIcon :name="voice.muted ? 'speakerOff' : 'speaker'" />
      </button>
      <button
        type="submit"
        :disabled="chat.busy || !draft.trim()"
        class="rounded-lg bg-accent px-4 py-2 font-medium text-surface hover:bg-accent-strong disabled:opacity-40"
      >
        {{ t('chat.send') }}
      </button>
    </form>
    </section>
  </div>
</template>
