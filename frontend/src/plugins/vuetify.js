// Styles
import '@mdi/font/css/materialdesignicons.css' // Nous garderons MDI pour l'instant, Tabler sera intégré via composants
import 'vuetify/styles'

// Vuetify
import { createVuetify } from 'vuetify'

// Thème CyberPlume — refonte design (déc. 2026) : « atelier d'écriture »
// Papier crème, encre profonde, sarcelle/bleu assombries pour des contrastes
// texte ≥ 4.5:1 (l'ancien primary #4DB1AB en blanc sur fond clair était illisible).
const cyberPlumeTheme = {
  dark: false,
  colors: {
    background: '#F7F3EA', // papier chaud
    surface: '#FFFFFF',
    'surface-variant': '#EAF0EC', // vert-de-gris très pâle (remplace le bleu ciel saturé)
    primary: '#0E7A73',
    'primary-darken-1': '#0A5F59',
    secondary: '#2F5DA3',
    'secondary-darken-1': '#244A82',
    accent: '#B45309',
    error: '#C62828',
    info: '#2F5DA3',
    success: '#2F7D4F',
    warning: '#8A5A00',

    'on-background': '#1E2A27',
    'on-surface': '#1E2A27',
    'on-surface-variant': '#3D4F4A',
    'on-primary': '#FFFFFF',
    'on-secondary': '#FFFFFF',
    'on-accent': '#FFFFFF',
    'on-error': '#FFFFFF',
    'on-success': '#FFFFFF',
    'on-warning': '#FFFFFF',
  },
  variables: {
    'font-family-base': "'Lato', sans-serif",
    'font-family-headings': "'Merriweather', serif",
    'border-radius-root': '10px',
  }
}

// Thème sombre assorti : mêmes teintes, relevées pour rester lisibles sur fond nuit.
const cyberPlumeDarkTheme = {
  dark: true,
  colors: {
    background: '#141816',
    surface: '#1E2421',
    'surface-variant': '#2B342F',
    primary: '#3DB9AC',
    'primary-darken-1': '#2A9A8E',
    secondary: '#84AEE3',
    'secondary-darken-1': '#6B97D2',
    accent: '#E8A23D',
    error: '#F2807A',
    info: '#84AEE3',
    success: '#63C78A',
    warning: '#E8B34B',

    'on-background': '#E9EFEB',
    'on-surface': '#E9EFEB',
    'on-surface-variant': '#C2CFC8',
    'on-primary': '#052E2A',
    'on-secondary': '#0B1E3A',
    'on-accent': '#2A1A00',
    'on-error': '#2A0505',
    'on-success': '#05240F',
    'on-warning': '#2A1E00',
  },
  variables: {
    'font-family-base': "'Lato', sans-serif",
    'font-family-headings': "'Merriweather', serif",
    'border-radius-root': '10px',
  }
}

// Restaure le thème choisi (par défaut clair) — bascule dans App.vue.
let defaultTheme = 'cyberPlumeTheme'
try {
  if (localStorage.getItem('cyberplume_theme') === 'dark') defaultTheme = 'cyberPlumeDark'
} catch { /* localStorage indisponible : thème clair */ }

export default createVuetify({
  theme: {
    defaultTheme,
    themes: {
      cyberPlumeTheme,
      cyberPlumeDark: cyberPlumeDarkTheme,
    },
  },
  // Configuration globale des composants
  defaults: {
    VCard: {
      elevation: 1,
      rounded: 'xl',
    },
    VBtn: {
      rounded: 'lg',
      style: { textTransform: 'none', letterSpacing: 'normal' }
    },
    VDialog: {
      rounded: 'xl'
    },
    VList: {
      // Densité confortable par défaut : cibles tactiles et lisibilité (les menus
      // qui veulent du compact le déclarent eux-mêmes).
      density: 'default'
    },
    VListItem: {
      rounded: 'lg'
    },
    VTextField: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
      rounded: 'lg'
    },
    VSelect: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
      rounded: 'lg'
    },
    VTextarea: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
      rounded: 'lg'
    },
    VFileInput: {
      variant: 'outlined',
      density: 'comfortable',
      color: 'primary',
      rounded: 'lg'
    },
    VChip: {
      rounded: 'lg'
    },
    VAlert: {
      rounded: 'lg'
    }
  }
})
