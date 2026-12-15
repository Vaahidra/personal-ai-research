<script setup lang="ts">
import { ref } from 'vue'
import { useConversationStore } from '@/stores/conversation'

const conversation = useConversationStore()
const draft = ref('')

async function submit() {
  const text = draft.value
  if (!text.trim() || conversation.loading) return
  draft.value = ''
  await conversation.send(text)
}
</script>

<template>
  <div class="d-flex flex-column chat-root">
    <v-container class="flex-grow-1 overflow-y-auto" style="max-width: 860px">
      <div v-if="conversation.messages.length === 0" class="d-flex flex-column align-center justify-center text-center h-100">
        <v-icon icon="mdi-message-outline" size="48" color="secondary" class="mb-3" />
        <h1 class="text-h6">Aucune conversation</h1>
        <p class="text-body-2 text-medium-emphasis mt-2">Les échanges avec l’assistant apparaîtront ici.</p>
      </div>
      <div v-else class="d-flex flex-column ga-3" aria-live="polite">
        <div
          v-for="message in conversation.messages"
          :key="message.id"
          class="d-flex"
          :class="message.role === 'user' ? 'justify-end' : 'justify-start'"
        >
          <v-sheet
            :color="message.role === 'user' ? 'primary' : undefined"
            border
            rounded="lg"
            class="pa-3 text-body-2"
            style="max-width: 85%; white-space: pre-wrap"
          >
            {{ message.content }}
          </v-sheet>
        </div>
        <v-progress-linear v-if="conversation.loading" indeterminate color="primary" aria-label="Réponse en cours" />
      </div>
    </v-container>

    <v-container class="flex-grow-0 pt-0" style="max-width: 860px">
      <v-alert v-if="conversation.error" type="error" variant="tonal" density="compact" class="mb-2">
        {{ conversation.error }}
      </v-alert>
      <form aria-label="Envoyer un message" @submit.prevent="submit">
        <v-textarea
          v-model="draft"
          label="Votre message"
          rows="1"
          max-rows="8"
          auto-grow
          hide-details
          @keydown.enter.exact.prevent="submit"
        >
          <template #append-inner>
            <v-btn
              icon="mdi-send"
              color="primary"
              size="small"
              type="submit"
              :disabled="conversation.loading || !draft.trim()"
              :loading="conversation.loading"
              aria-label="Envoyer"
            />
          </template>
        </v-textarea>
      </form>
    </v-container>
  </div>
</template>

<style scoped>
.chat-root {
  height: calc(100vh - var(--v-layout-top, 48px));
}
</style>
