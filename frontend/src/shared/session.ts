import { useSyncExternalStore } from 'react'

const KEY = 'firstgear.token'
const listeners = new Set<() => void>()

export function getToken() {
  return localStorage.getItem(KEY)
}

/** Log in with a token, or out with null. Screens follow by themselves. */
export function setToken(token: string | null) {
  if (token) localStorage.setItem(KEY, token)
  else localStorage.removeItem(KEY)
  listeners.forEach((listener) => listener())
}

// Logging in or out in another tab.
window.addEventListener('storage', (event) => {
  if (event.key === KEY || event.key === null) listeners.forEach((listener) => listener())
})

export function onTokenChange(listener: () => void) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export function useToken() {
  return useSyncExternalStore(onTokenChange, getToken)
}
