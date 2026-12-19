import { Search } from '@/features/office/Search'
import type { LucideIcon } from 'lucide-react'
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
    <div className="ml-auto flex items-center gap-2 text-sm">
      <span className="max-w-40 truncate text-muted-foreground">
        {(me?.learner ?? me?.instructor)?.name ?? me?.email}
      </span>
      <Button variant="ghost" className="h-11" onClick={() => setToken(null)}>
        Log out
      </Button>
    </div>
  )
}

// A section's first item is its home, so it is only current on its exact path.
const isHome = (nav: NavItem[], item: NavItem) => item === nav[0]

/** Learner and Instructor: tabs at the bottom, within reach of a thumb. */
export function PhoneShell({ nav, children }: ShellProps) {
  return (
    <div className="mx-auto flex min-h-dvh max-w-lg flex-col">
      <header className="flex h-14 items-center border-b pr-1 pl-4 print:hidden">
        <b>FirstGear</b>
        <Account />
      </header>
      <main className="flex-1 p-4">
        {children}
      </main>
      <nav
        aria-label="Main"
        className="sticky bottom-0 flex border-t bg-background pb-[env(safe-area-inset-bottom)] print:hidden"
      >
        {nav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={isHome(nav, item)}
            className="flex min-h-14 flex-1 flex-col items-center justify-center gap-1 border-t-2 border-transparent text-xs text-muted-foreground aria-[current=page]:border-primary aria-[current=page]:font-semibold aria-[current=page]:text-primary"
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
      <header className="flex min-h-14 flex-wrap items-center gap-x-6 border-b px-6 print:hidden">
        <b>FirstGear</b>
        <nav aria-label="Main" className="flex flex-wrap gap-1">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={isHome(nav, item)}
              className="flex h-11 items-center gap-2 rounded-md px-3 text-sm text-muted-foreground hover:bg-muted aria-[current=page]:bg-muted aria-[current=page]:font-semibold aria-[current=page]:text-primary"
            >
              <item.icon aria-hidden className="size-4" />
              {item.label}
            </NavLink>
          ))}
        </nav>
        <Search />
        <Account />
      </header>
      <main className="p-6">
        {children}
      </main>
    </div>
  )
}
