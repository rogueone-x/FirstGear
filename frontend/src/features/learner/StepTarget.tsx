import { useEffect, useRef, type ReactNode } from 'react'
import { useLocation } from 'react-router'

export function StepTarget({ id, children }: { id: string; children: ReactNode }) {
  const { hash } = useLocation()
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (hash === `#${id}`) {
      ref.current?.focus({ preventScroll: true })
      ref.current?.scrollIntoView({ block: 'start' })
    }
  }, [hash, id])
  return <div className="min-w-0 scroll-mt-(--content-scroll-offset) rounded-xl focus-visible:ring-2 focus-visible:ring-ring" id={id} tabIndex={-1} ref={ref}>{children}</div>
}
