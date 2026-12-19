import type { ReactNode } from 'react'

/** A screen with nothing on it yet. Say what will appear and how to get started. */
export function EmptyScreen({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="mt-6 rounded-lg border border-dashed p-6 text-muted-foreground">{children}</p>
    </section>
  )
}
