<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useDisplay, useTheme } from 'vuetify'
import { useAppStore } from '@/stores/app'

const app = useAppStore()
const route = useRoute()
const theme = useTheme()
const { mdAndUp } = useDisplay()

// Sur desktop le drawer est permanent et ouvert ; sur mobile il est temporaire.
const drawer = ref<boolean | null>(null)

const isDark = computed(() => theme.global.current.value.dark)
const title = computed(() => (route.meta.title as string | undefined) ?? app.appName)

const status = computed(() => {
  switch (app.apiStatus) {
    case 'online':
      return { color: 'success', label: 'API connectée' }
    case 'offline':
      return { color: 'error', label: 'API injoignable' }
    case 'checking':
      return { color: 'secondary', label: 'Vérification de l’API…' }
    default:
      return { color: 'secondary', label: 'État de l’API inconnu' }
  }
})

function toggleTheme() {
  theme.change(isDark.value ? 'light' : 'dark')
}

onMounted(() => app.checkHealth())
</script>

<template>
  <v-navigation-drawer v-model="drawer" :permanent="mdAndUp" :temporary="!mdAndUp" aria-label="Navigation principale">
    <v-list-item :title="app.appName" prepend-icon="mdi-book-search-outline" class="py-4" />
    <div class="px-3 pb-2">
      <v-btn block color="primary" prepend-icon="mdi-plus" disabled>Nouvelle conversation</v-btn>
    </div>
    <v-divider />
    <v-list nav aria-label="Pages">
      <v-list-item to="/" exact prepend-icon="mdi-chat-outline" title="Conversation" />
      <v-list-item to="/settings" prepend-icon="mdi-cog-outline" title="Paramètres" />
    </v-list>
  </v-navigation-drawer>

  <v-app-bar flat border="b" density="compact">
    <v-app-bar-nav-icon v-if="!mdAndUp" aria-label="Ouvrir le menu" @click="drawer = !drawer" />
    <v-app-bar-title>{{ title }}</v-app-bar-title>
    <v-chip :color="status.color" size="small" variant="tonal" role="status" :aria-label="status.label" class="mr-2">
      <v-icon start size="x-small" icon="mdi-circle" />
      {{ status.label }}
    </v-chip>
    <v-btn
      icon="mdi-theme-light-dark"
      variant="text"
      :aria-label="isDark ? 'Passer au thème clair' : 'Passer au thème sombre'"
      @click="toggleTheme"
    />
  </v-app-bar>

  <v-main>
    <router-view />
  </v-main>
</template>
