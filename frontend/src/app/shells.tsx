import { Search } from '@/features/office/Search'
import { ChevronDown, CircleUserRound, LogOut, type LucideIcon } from 'lucide-react'
import { Brand } from './Brand'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/shared/ui/dropdown-menu'
import type { ReactNode } from 'react'
import { NavLink } from 'react-router'
import { setToken } from '@/shared/session'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'

export type NavItem = { to: string; label: string; icon: LucideIcon }
type ShellProps = { nav: NavItem[]; children: ReactNode }

function Account() {
  const { data: me } = useMe()
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" className="ml-auto h-11 min-w-0 shrink px-2">
          <CircleUserRound aria-hidden />
          <span className="max-w-32 truncate">{(me?.learner ?? me?.instructor)?.name ?? me?.email}</span>
          <ChevronDown aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-48">
        <DropdownMenuLabel>{me?.email}</DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem className="min-h-11" onSelect={() => setToken(null)}>
          <LogOut aria-hidden />Log out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

// A section's first item is its home, so it is only current on its exact path.
const isHome = (nav: NavItem[], item: NavItem) => item === nav[0]

/** Learner and Instructor: tabs at the bottom, within reach of a thumb. */
export function PhoneShell({ nav, children }: ShellProps) {
  return (
    <div className="mx-auto flex min-h-dvh max-w-xl flex-col sm:border-x print:border-0">
      <header className="flex items-center gap-2 border-b bg-card px-4 pt-[max(.5rem,env(safe-area-inset-top))] pb-2 print:hidden">
        <Brand />
        <Account />
      </header>
      <main className="flex-1 px-4 py-6 wrap-anywhere sm:px-6 print:p-0 [&_[data-slot=button]]:min-h-11 [&_[data-slot=input]]:min-h-11 [&_select]:min-h-11">
        {children}
      </main>
      <nav
        aria-label="Main"
        className="sticky bottom-0 z-20 flex border-t bg-card px-1 pt-1 pb-[max(.25rem,env(safe-area-inset-bottom))] print:hidden"
      >
        {nav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={isHome(nav, item)}
            className="flex min-h-14 flex-1 flex-col items-center justify-center gap-1 rounded-lg text-center text-xs text-muted-foreground hover:bg-muted aria-[current=page]:bg-secondary aria-[current=page]:font-semibold aria-[current=page]:text-primary"
          >
            <item.icon aria-hidden className="size-5" />
            {item.label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}

/** Office: navigation along the top. */
export function DesktopShell({ nav, children }: ShellProps) {
  return (
    <div className="min-h-dvh">
      <header className="sticky top-0 z-30 border-b bg-card print:hidden">
        <div className="mx-auto flex max-w-[1800px] flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2 lg:px-8 print:hidden">
        <Brand />
        <nav aria-label="Main" className="order-last flex w-full gap-1 overflow-x-auto xl:order-none xl:w-auto">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={isHome(nav, item)}
              className="flex h-10 shrink-0 items-center gap-2 rounded-md px-3 text-sm font-medium text-muted-foreground hover:bg-muted aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground"
            >
              <item.icon aria-hidden className="size-4" />
              {item.label}
            </NavLink>
          ))}
        </nav>
        <Search />
        <Account />
        </div>
      </header>
      <main className="mx-auto max-w-[1800px] px-4 py-6 wrap-anywhere [--content-scroll-offset:10.75rem] sm:[--content-scroll-offset:8rem] lg:px-8 xl:[--content-scroll-offset:5rem] print:p-0">
        {children}
      </main>
    </div>
  )
}
