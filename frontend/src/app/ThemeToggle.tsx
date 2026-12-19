import { Moon, Sun } from 'lucide-react'
import { Button } from '@/shared/ui/button'

export function ThemeToggle() {
  function toggle() {
    const dark = document.documentElement.classList.toggle('dark')
    try {
      localStorage.setItem('firstgear-theme', dark ? 'dark' : 'light')
    } catch {
      // The theme still changes when browser storage is unavailable.
    }
  }

  return (
    <Button type="button" variant="ghost" size="icon" className="size-11 print:hidden" onClick={toggle}>
      <Moon aria-hidden className="dark:hidden" />
      <span className="sr-only dark:hidden">Switch to dark mode</span>
      <Sun aria-hidden className="hidden dark:block" />
      <span className="sr-only hidden dark:block">Switch to light mode</span>
    </Button>
  )
}
