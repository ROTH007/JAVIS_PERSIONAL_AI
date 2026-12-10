<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { t } from '../i18n'
import { useChatStore } from '../stores/chat'

const chat = useChatStore()
const draft = ref('')
const scroller = ref<HTMLElement | null>(null)

async function submit(): Promise<void> {
  const text = draft.value
  draft.value = ''
  await chat.send(text)
}

watch(
  () => chat.messages.map((m) => m.content).join(''),
  async () => {
    await nextTick()
    if (scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight
  },
)
</script>

<template>
  <section class="flex h-full flex-col">
    <div ref="scroller" class="flex-1 space-y-4 overflow-y-auto p-6">
      <p v-if="!chat.messages.length" class="mt-24 text-center text-lg text-slate-400">
        {{ t('chat.empty') }}
      </p>
      <div
        v-for="(m, i) in chat.messages"
        :key="i"
        class="max-w-3xl rounded-lg px-4 py-3"
        :class="m.role === 'user' ? 'ml-auto bg-navy-700 text-slate-100' : 'border border-navy-700 bg-navy-900'"
        data-test="message"
      >
        <p class="whitespace-pre-wrap">{{ m.content }}<span v-if="m.role === 'assistant' && !m.content && !m.error" class="animate-pulse text-accent">▍</span></p>
        <p v-if="m.error" class="mt-2 text-sm text-red-400">{{ m.error }}</p>
        <p v-if="m.steps?.length" class="mt-2 text-xs text-slate-500">pipeline: {{ m.steps.join(' → ') }}</p>
      </div>
    </div>
    <form class="flex gap-3 border-t border-navy-700 bg-navy-900 p-4" @submit.prevent="submit">
      <input
        v-model="draft"
        :placeholder="t('chat.placeholder')"
        class="flex-1 rounded-md border border-navy-700 bg-navy-950 px-4 py-2 text-slate-100 outline-none focus:border-accent"
        data-test="chat-input"
      />
      <button
        type="submit"
        :disabled="chat.busy || !draft.trim()"
        class="rounded-md bg-accent px-5 py-2 font-medium text-navy-950 disabled:opacity-40"
      >
        {{ t('chat.send') }}
      </button>
    </form>
  </section>
</template>
