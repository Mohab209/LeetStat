import { create } from 'zustand'
import { persist } from 'zustand/middleware'

type Language = 'ar' | 'en'

interface LanguageState {
  language: Language
  setLanguage: (language: Language) => void
  toggleLanguage: () => void
}

function applyLanguageAttrs(language: Language) {
  const root = document.documentElement
  root.setAttribute('lang', language)
  root.setAttribute('dir', language === 'ar' ? 'rtl' : 'ltr')
}

export const useLanguageStore = create<LanguageState>()(
  persist(
    (set, get) => ({
      language: 'ar',
      setLanguage: (language) => {
        applyLanguageAttrs(language)
        set({ language })
      },
      toggleLanguage: () => {
        const next: Language = get().language === 'ar' ? 'en' : 'ar'
        get().setLanguage(next)
      },
    }),
    {
      name: 'leetstat-language',
      onRehydrateStorage: () => (state) => {
        if (state) applyLanguageAttrs(state.language)
      },
    }
  )
)
