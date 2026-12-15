import 'vuetify/styles'
import { createVuetify } from 'vuetify'

export default createVuetify({
  theme: {
    defaultTheme: 'light',
    themes: {
      light: {
        dark: false,
        colors: {
          background: '#F7F8FA',
          surface: '#FFFFFF',
          primary: '#3F51B5',
          secondary: '#607D8B',
          error: '#C62828',
          success: '#2E7D32',
        },
      },
      dark: {
        dark: true,
        colors: {
          background: '#121417',
          surface: '#1A1D21',
          primary: '#8C9EFF',
          secondary: '#90A4AE',
          error: '#EF5350',
          success: '#66BB6A',
        },
      },
    },
  },
  defaults: {
    VBtn: { variant: 'flat', rounded: 'lg' },
    VTextField: { variant: 'outlined', density: 'comfortable' },
    VTextarea: { variant: 'outlined', density: 'comfortable' },
    VCard: { rounded: 'lg', elevation: 0, border: true },
  },
})
