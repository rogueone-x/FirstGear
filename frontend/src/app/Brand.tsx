import { Gauge } from 'lucide-react'
import type { ReactNode } from 'react'
import { Card } from '@/shared/ui/card'
import { ThemeToggle } from './ThemeToggle'

export function Brand() {
  return (
    <span className="inline-flex shrink-0 items-center gap-2 text-lg font-bold tracking-tight">
      <span className="grid size-8 place-items-center rounded-lg bg-primary text-primary-foreground">
        <Gauge className="size-5" aria-hidden />
      </span>
      FirstGear
    </span>
  )
}

export function AuthPage({ children }: { children: ReactNode }) {
  return (
    <main className="mx-auto grid min-h-dvh max-w-md content-center gap-6 px-5 py-10">
      <header className="relative flex items-center justify-center">
        <Brand />
        <div className="absolute right-0"><ThemeToggle /></div>
      </header>
      <Card className="p-6 sm:p-8">{children}</Card>
    </main>
  )
}
