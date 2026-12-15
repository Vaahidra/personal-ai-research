import { defineStore } from 'pinia'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  createdAt: string
}

export const useConversationStore = defineStore('conversation', {
  state: () => ({
    messages: [] as Message[],
  }),
})
