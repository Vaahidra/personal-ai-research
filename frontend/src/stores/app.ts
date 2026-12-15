import { defineStore } from 'pinia'
import { getHealth } from '@/services/health'

export type ApiStatus = 'unknown' | 'checking' | 'online' | 'offline'

export const useAppStore = defineStore('app', {
  state: () => ({
    appName: import.meta.env.VITE_APP_NAME || 'Personal AI Research',
    apiStatus: 'unknown' as ApiStatus,
  }),
  actions: {
    async checkHealth() {
      this.apiStatus = 'checking'
      try {
        await getHealth()
        this.apiStatus = 'online'
      } catch {
        this.apiStatus = 'offline'
      }
    },
  },
})
