import { Search } from '@/features/office/Search'
import { CalendarClock, ChevronDown, CircleUserRound, LogOut, type LucideIcon } from 'lucide-react'
import { Brand } from './Brand'
import { ThemeToggle } from './ThemeToggle'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/shared/ui/dropdown-menu'
import type { ReactNode } from 'react'
import { Link, useLocation } from 'react-router'
import { logOut, RouteFocus, useTaskState } from '@/app/navigation'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'

/** `also` lists other paths that belong to the item, such as a record opened from its list. */
export type NavItem = { to: string; label: string; icon: LucideIcon; also?: string[] }
type ShellProps = { nav: NavItem[]; children: ReactNode }

function Account() {
  const { data: me } = useMe()
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" className="h-11 min-w-0 shrink px-2">
          <CircleUserRound aria-hidden />
          <span className="max-w-32 truncate max-[350px]:max-w-20">{(me?.learner ?? me?.instructor)?.name ?? me?.email}</span>
          <ChevronDown aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-48">
        <DropdownMenuLabel>{me?.email}</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {me?.role === 'learner' && <DropdownMenuItem asChild className="min-h-11">
          <Link to="/learner/preferences"><CalendarClock aria-hidden />Availability</Link>
        </DropdownMenuItem>}
        <DropdownMenuItem className="min-h-11" onSelect={logOut}>
          <LogOut aria-hidden />Log out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

/** The item that a path belongs to. The first one is the role's home, so it has whatever is left. */
function useCurrent(nav: NavItem[]) {
  const { pathname } = useLocation()
  return nav.slice(1).find(({ to, also = [] }) =>
    [to, ...also].some((path) => pathname === path || pathname.startsWith(`${path}/`))) ?? nav[0]
}

function SkipLink() {
  return <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded focus:bg-card focus:p-3 focus:shadow"
    onClick={(event) => { event.preventDefault(); document.getElementById('main')?.focus() }}>Skip to content</a>
}

function WrongRole() {
  if (!useTaskState()?.wrongRole) return null
  return <p role="status" className="mb-4 rounded-lg border bg-muted/50 p-3">
    That link is for a different kind of account, so here is your own Today.
  </p>
}

/** Learner and Instructor: tabs at the bottom, within reach of a thumb. */
export function PhoneShell({ nav, children }: ShellProps) {
  const current = useCurrent(nav)
  return (
    <div className="mx-auto flex min-h-dvh max-w-2xl flex-col sm:border-x print:border-0">
      <SkipLink /><RouteFocus />
      <header className="flex items-center gap-2 border-b bg-card px-4 pt-[max(.5rem,env(safe-area-inset-top))] pb-2 print:hidden">
        <Brand />
        <div className="ml-auto flex min-w-0 items-center gap-1">
          <ThemeToggle />
          <Account />
        </div>
      </header>
      <main id="main" tabIndex={-1} className="flex-1 px-4 py-4 outline-none wrap-anywhere sm:px-6 print:p-0 [&_[data-slot=button]]:min-h-11 [&_[data-slot=input]]:min-h-11 [&_select]:min-h-11">
        <WrongRole />
        {children}
      </main>
      <nav
        aria-label="Main"
        className="sticky bottom-0 z-20 flex border-t bg-card px-1 pt-1 pb-[max(.25rem,env(safe-area-inset-bottom))] print:hidden"
      >
        {nav.map((item) => (
          <Link
            key={item.to}
            to={item.to}
            aria-current={item === current ? 'page' : undefined}
            className="flex min-h-14 flex-1 flex-col items-center justify-center gap-1 rounded-lg text-center text-xs text-muted-foreground hover:bg-muted aria-[current=page]:bg-secondary aria-[current=page]:font-semibold aria-[current=page]:text-primary"
          >
            <item.icon aria-hidden className="size-5" />
            {item.label}
          </Link>
        ))}
      </nav>
    </div>
  )
}

/** Office: navigation along the top. */
export function DesktopShell({ nav, children }: ShellProps) {
  const current = useCurrent(nav)
  return (
    <div className="min-h-dvh">
      <SkipLink /><RouteFocus />
      <header className="sticky top-0 z-30 border-b bg-card print:hidden">
        <div className="mx-auto flex max-w-[1800px] flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2 lg:px-8 print:hidden">
        <Brand />
        <nav aria-label="Main" className="order-last flex w-full flex-wrap gap-1 lg:order-none lg:w-auto">
          {nav.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              aria-current={item === current ? 'page' : undefined}
              className="flex h-10 shrink-0 items-center gap-2 rounded-md px-3 text-sm font-medium text-muted-foreground max-sm:h-11 max-sm:px-2.5 hover:bg-muted aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground"
            >
              <item.icon aria-hidden className="size-4 max-sm:hidden" />
              {item.label}
            </Link>
          ))}
        </nav>
        <Search />
        <div className="ml-auto flex min-w-0 items-center gap-1 sm:ml-0">
          <ThemeToggle />
          <Account />
        </div>
        </div>
      </header>
      <main id="main" tabIndex={-1} className="mx-auto max-w-[1800px] px-4 py-5 outline-none wrap-anywhere [--content-scroll-offset:10.75rem] sm:[--content-scroll-offset:8rem] lg:px-8 lg:[--content-scroll-offset:5rem] print:p-0">
        <WrongRole />
        {children}
      </main>
    </div>
  )
}
