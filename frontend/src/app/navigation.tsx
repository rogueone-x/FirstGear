import { useEffect, useRef, useState, type ComponentProps, type ReactNode } from 'react'
import { ArrowLeft } from 'lucide-react'
import { Link, useBlocker, useLocation, useNavigate, useNavigationType, useSearchParams } from 'react-router'
import type { Role } from '@/shared/api/client'
import { getToken, onTokenChange, setToken } from '@/shared/session'
import { Button } from '@/shared/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/shared/ui/dialog'

export const HOME: Record<Role, string> = { learner: '/learner', instructor: '/instructor', office: '/office' }

// Where someone was going when they had to log in. Only our own paths, and never another role's.

const INTENDED = 'firstgear.intended'
const SIGNED_OUT = 'firstgear.signed-out'
const VIEW = 'firstgear.view:'
const MEMO = 'firstgear.memo:'

const belongsTo = (path: string, role: Role) =>
  path === HOME[role] || path.startsWith(`${HOME[role]}/`) || path.startsWith(`${HOME[role]}?`)

export function rememberIntended(path: string) {
  if (!sessionStorage.getItem(SIGNED_OUT)) sessionStorage.setItem(INTENDED, path)
}

export function intendedFor(role: Role) {
  const path = sessionStorage.getItem(INTENDED)
  return { path: path && belongsTo(path, role) ? path : HOME[role], wrongRole: Boolean(path && !belongsTo(path, role)) }
}

export function forgetIntended() {
  sessionStorage.removeItem(INTENDED)
  sessionStorage.removeItem(SIGNED_OUT)
}

/** Log out on purpose, which forgets where they were and what they had searched for. */
export function logOut() {
  sessionStorage.removeItem(INTENDED)
  sessionStorage.setItem(SIGNED_OUT, '1')
  setToken(null)
}

// Names and phone numbers that were searched for never outlive the login.
onTokenChange(() => {
  Object.keys(sessionStorage).filter((key) => key.startsWith(MEMO) || key.startsWith(VIEW))
    .forEach((key) => sessionStorage.removeItem(key))
})

// An address that was typed in or followed from elsewhere starts afresh. Only Back and reload restore.
const [opened] = performance.getEntriesByType('navigation') as PerformanceNavigationTiming[]
if (opened?.type === 'navigate') {
  Object.keys(sessionStorage).filter((key) => key.startsWith(`${MEMO}default`) || key.startsWith(`${VIEW}default`))
    .forEach((key) => sessionStorage.removeItem(key))
}

// Links that know the way back

type TaskState = {
  back?: string
  committed?: boolean
  wrongRole?: boolean
  prefill?: string
  /** What was done on the page before, for the next one to report. */
  done?: string
} | null
export const useTaskState = () => useLocation().state as TaskState

/** Opens a task, which then offers "Back to [back]". */
export function TaskLink({ back, state, ...props }: ComponentProps<typeof Link> & { back: string }) {
  return <Link {...props} state={{ ...state, back }} />
}

/** Goes back to exactly where a task was opened, or to its usual parent if it was opened afresh. */
export function BackLink({ to, label }: { to: string; label: string }) {
  const navigate = useNavigate()
  const back = useTaskState()?.back
  return (
    <Link to={to} className="-ml-1 inline-flex min-h-9 items-center gap-1 justify-self-start px-1 text-primary hover:underline max-md:min-h-11 print:hidden"
      onClick={(event) => {
        if (!back || event.metaKey || event.ctrlKey || event.shiftKey) return
        event.preventDefault()
        void navigate(-1)
      }}>
      <ArrowLeft aria-hidden className="size-4" />{back ? `Back to ${back}` : label}
    </Link>
  )
}

/** The query string as state. Changing it keeps the way back, and adds no history unless asked to. */
export function useQueryState() {
  const [params, setParams] = useSearchParams()
  const { state } = useLocation()
  const update = (patch: Record<string, string | null | undefined>, { push = false } = {}) => setParams((current) => {
    const next = new URLSearchParams(current)
    Object.entries(patch).forEach(([name, value]) => value ? next.set(name, value) : next.delete(name))
    return next
  }, { replace: !push, state: state as unknown })
  return [params, update] as const
}

/** One of the allowed values, or the default for anything else. */
export const oneOf = <T extends string>(value: string | null, allowed: readonly T[], otherwise: T) =>
  allowed.find((item) => item === value) ?? otherwise

/** Kept for this visit to this page only, so private text such as a name stays out of the address. */
export function useEntryState(name: string, initial = '') {
  const { key, pathname } = useLocation()
  // A page opened from the address bar always has the same key, so the path has to be part of it.
  const entry = `${MEMO}${key}:${pathname}:${name}`
  const [value, setValue] = useState(() => sessionStorage.getItem(entry) ?? initial)
  useEffect(() => {
    if (value) sessionStorage.setItem(entry, value)
    else sessionStorage.removeItem(entry)
  }, [entry, value])
  return [value, setValue] as const
}

// Focus and scroll across pages

type Saved = { y: number; id?: string; section?: string; scrolls: Record<string, [number, number]> }

function saveView(key: string, link: Element) {
  const scrolls: Saved['scrolls'] = {}
  document.querySelectorAll<HTMLElement>('[data-keep-scroll]').forEach((node) => {
    scrolls[node.dataset.keepScroll!] = [node.scrollLeft, node.scrollTop]
  })
  const saved: Saved = {
    y: window.scrollY, scrolls, id: link.closest('[id]')?.id,
    section: link.closest('section[aria-labelledby]')?.getAttribute('aria-labelledby') ?? undefined,
  }
  sessionStorage.setItem(VIEW + key, JSON.stringify(saved))
}

function focusOn(node: HTMLElement, preventScroll = true) {
  if (!node.matches('a, button, input, select, textarea, [tabindex]')) node.tabIndex = -1
  node.focus({ preventScroll })
}

/** Run once the page has what it needs, or after a while with whatever there is. */
function whenReady(ready: () => boolean, run: () => void) {
  if (ready()) return run()
  const finish = () => { observer.disconnect(); clearTimeout(timer); run() }
  const observer = new MutationObserver(() => { if (ready()) finish() })
  observer.observe(document.body, { childList: true, subtree: true })
  const timer = setTimeout(finish, 4_000)
}

/** Focuses the page's heading, and again if loading puts another in its place, until it is used. */
function focusHeading(still: () => boolean) {
  const heading = document.querySelector<HTMLElement>('main h1')
  if (!heading) return
  focusOn(heading)
  const stop = () => { observer.disconnect(); clearTimeout(timer); window.removeEventListener('keydown', stop); window.removeEventListener('pointerdown', stop) }
  const observer = new MutationObserver(() => {
    if (!still()) return stop()
    if (document.activeElement !== document.body) return
    const next = document.querySelector<HTMLElement>('main h1')
    if (next) focusOn(next)
  })
  observer.observe(document.body, { childList: true, subtree: true })
  const timer = setTimeout(stop, 10_000)
  window.addEventListener('keydown', stop)
  window.addEventListener('pointerdown', stop)
}

/** Moves focus to a new page's heading, and puts it back where it was on Back. */
export function RouteFocus() {
  const location = useLocation()
  const type = useNavigationType()
  const current = useRef('')
  const lastPlace = useRef<string | null>(null)
  const { key, pathname, search, hash } = location

  useEffect(() => {
    const save = (event: MouseEvent) => {
      const link = event.target instanceof Element && event.target.closest('a[href]')
      if (link) saveView(key + pathname, link)
    }
    document.addEventListener('click', save, { capture: true })
    return () => document.removeEventListener('click', save, { capture: true })
  }, [key, pathname])

  useEffect(() => {
    const params = new URLSearchParams(search)
    const place = [pathname, params.get('task'), pathname === '/office' && params.get('view'), hash].join('|')
    const isNew = lastPlace.current !== place
    lastPlace.current = place
    if (!isNew || current.current === key) return
    current.current = key
    const still = () => current.current === key
    const stored = type === 'POP' ? sessionStorage.getItem(VIEW + key + pathname) : null
    if (stored) {
      const saved = JSON.parse(stored) as Saved
      whenReady(() => !saved.id || document.getElementById(saved.id) !== null, () => {
        if (!still()) return
        Object.entries(saved.scrolls).forEach(([name, [left, top]]) =>
          document.querySelector(`[data-keep-scroll="${name}"]`)?.scrollTo(left, top))
        window.scrollTo(0, saved.y)
        // What they opened may be resolved by now. Its section is the nearest thing left.
        const node = [saved.id, saved.section].map((id) => id ? document.getElementById(id) : null).find(Boolean)
          ?? document.querySelector<HTMLElement>('main h1')
        if (node) focusOn(node)
      })
      return
    }
    if (hash) {
      whenReady(() => document.getElementById(hash.slice(1)) !== null, () => {
        const node = document.getElementById(hash.slice(1)) ?? document.querySelector<HTMLElement>('main h1')
        if (still() && node) focusOn(node, false)
      })
      return
    }
    if (type === 'POP') return
    window.scrollTo(0, 0)
    whenReady(() => document.querySelector('main h1') !== null, () => {
      if (still()) focusHeading(still)
    })
  }, [hash, key, pathname, search, type])
  return null
}

/** Asks before leaving a form with something typed in it. Use one on a page. */
export function UnsavedChanges({ when, keptHere = false, children = 'What you entered here hasn’t been saved.' }: {
  when: boolean
  /** The page keeps what was typed while it switches between its own tasks. */
  keptHere?: boolean
  children?: ReactNode
}) {
  const blocker = useBlocker(({ currentLocation, nextLocation }) => when && getToken() !== null
    && !(nextLocation.state as TaskState)?.committed
    && (currentLocation.pathname !== nextLocation.pathname || (!keptHere && currentLocation.search !== nextLocation.search)))
  useEffect(() => {
    if (!when) return
    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [when])
  if (blocker.state !== 'blocked') return null
  return (
    <Dialog open onOpenChange={(open) => { if (!open) blocker.reset() }}>
      <DialogContent showCloseButton={false}>
        <DialogTitle>Leave without saving?</DialogTitle>
        <DialogDescription>{children}</DialogDescription>
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => blocker.reset()}>Stay and keep editing</Button>
          <Button variant="outline" onClick={() => blocker.proceed()}>Discard changes</Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}
