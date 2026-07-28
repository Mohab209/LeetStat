import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'

interface User {
  id: number
  email: string
  username: string
  preferred_lang: string
}

interface AuthState {
  user: User | null
  token: string | null
  setAuth: (user: User, token: string) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      setAuth: (user, token) => set({ user, token }),
      logout: () => set({ user: null, token: null }),
    }),
    {
      name: 'leetstat-auth',
      // sessionStorage clears automatically when the tab/browser closes,
      // so the user is signed out next time they open the site — but a
      // normal page refresh within the same tab keeps them logged in.
      storage: createJSONStorage(() => sessionStorage),
    }
  )
)