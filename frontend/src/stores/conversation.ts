import { defineStore } from 'pinia'
import { streamChat } from '@/services/chat'
import type { ApiError } from '@/services/http'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  createdAt: string
}

// Limite du backend (POST /chat) : 50 messages au plus, le premier venant de l'utilisateur.
const MAX_HISTORY = 50

/** randomUUID n'existe pas hors contexte sécurisé (http hors localhost). */
const newId = (): string =>
  globalThis.crypto?.randomUUID?.() ?? `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`

export const useConversationStore = defineStore('conversation', {
  state: () => ({
    messages: [] as Message[],
    loading: false,
    error: null as string | null,
  }),
  actions: {
    async send(content: string) {
      const text = content.trim()
      if (!text || this.loading) return
      this.error = null
      const now = () => new Date().toISOString()
      this.messages.push({ id: newId(), role: 'user', content: text, createdAt: now() })
      // Historique envoyé au backend : tout sauf le message assistant en cours de remplissage.
      const history = this.messages.map(({ role, content }) => ({ role, content })).slice(-MAX_HISTORY)
      while (history.length > 1 && history[0].role !== 'user') history.shift()
      const assistant: Message = { id: newId(), role: 'assistant', content: '', createdAt: now() }
      this.messages.push(assistant)
      const index = this.messages.length - 1
      this.loading = true
      try {
        await streamChat(history, (delta) => {
          this.messages[index].content += delta
        })
      } catch (err) {
        this.error = (err as ApiError).message ?? 'Erreur inconnue'
      } finally {
        // Retire une bulle assistant restée vide (erreur avant tout texte).
        if (this.messages[index]?.content === '') this.messages.splice(index, 1)
        this.loading = false
      }
    },
  },
})
