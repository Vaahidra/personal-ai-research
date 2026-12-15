<script setup lang="ts">
import { ref } from 'vue'
import { useConversationStore } from '@/stores/conversation'

const conversation = useConversationStore()
const draft = ref('')
</script>

<template>
  <div class="d-flex flex-column chat-root">
    <v-container class="flex-grow-1 overflow-y-auto" style="max-width: 860px">
      <div v-if="conversation.messages.length === 0" class="d-flex flex-column align-center justify-center text-center h-100">
        <v-icon icon="mdi-message-outline" size="48" color="secondary" class="mb-3" />
        <h1 class="text-h6">Aucune conversation</h1>
        <p class="text-body-2 text-medium-emphasis mt-2">Les échanges avec l’assistant apparaîtront ici.</p>
      </div>
    </v-container>

    <v-container class="flex-grow-0 pt-0" style="max-width: 860px">
      <form aria-label="Envoyer un message" @submit.prevent>
        <v-textarea
          v-model="draft"
          label="Votre message"
          placeholder="L’envoi n’est pas encore disponible"
          rows="1"
          max-rows="8"
          auto-grow
          hide-details
        >
          <template #append-inner>
            <v-btn
              icon="mdi-send"
              color="primary"
              size="small"
              type="submit"
              disabled
              aria-label="Envoyer (fonctionnalité à venir)"
            />
          </template>
        </v-textarea>
      </form>
      <p class="text-caption text-medium-emphasis mt-1">Fonctionnalité à venir : l’envoi de messages n’est pas encore actif.</p>
    </v-container>
  </div>
</template>

<style scoped>
.chat-root {
  height: calc(100vh - var(--v-layout-top, 48px));
}
</style>
