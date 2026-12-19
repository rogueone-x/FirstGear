import { useSyncExternalStore } from 'react'

/** Whether a media query matches, for the few things that must move and not only look different. */
export function useMedia(query: string) {
  return useSyncExternalStore((changed) => {
    const media = window.matchMedia(query)
    media.addEventListener('change', changed)
    return () => media.removeEventListener('change', changed)
  }, () => window.matchMedia(query).matches)
}
