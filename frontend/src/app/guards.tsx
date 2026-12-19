import { useEffect, type ComponentType, type ReactNode } from 'react'
import { Link, Navigate, Outlet, useLocation } from 'react-router'
import { forgetIntended, HOME, intendedFor, logOut, rememberIntended } from '@/app/navigation'
import type { NavItem } from '@/app/shells'
import type { Role } from '@/shared/api/client'
import { useToken } from '@/shared/session'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'

/** What to show until we know who is logged in. */
function FindingYou() {
  const me = useMe()
  if (!me.isError || me.isFetching) {
    return <Loading>Loading…</Loading>
  }
  return (
    <div className="grid gap-4">
      <ErrorMessage>{me.error.message}</ErrorMessage>
      <Button onClick={() => me.refetch()}>Try again</Button>
    </div>
  )
}

/** Log in first, and then come back here. */
function LogInFirst() {
  const { pathname, search, hash } = useLocation()
  useEffect(() => rememberIntended(pathname + search + hash), [pathname, search, hash])
  return <Navigate to="/login" replace />
}

/**
 * One role's part of the app. Sends anyone else to their own. This is for convenience only: the
 * server checks access on every request.
 */
export function RoleSection({ role, shell: Shell, nav }: {
  role: Role
  shell: ComponentType<{ nav: NavItem[]; children: ReactNode }>
  nav: NavItem[]
}) {
  const token = useToken()
  const { data: me } = useMe()
  const arrived = me?.role === role
  useEffect(() => { if (arrived) forgetIntended() }, [arrived])

  if (!token) return <LogInFirst />
  if (me && !arrived) return <Navigate to={HOME[me.role]} replace state={{ wrongRole: true }} />
  return <Shell nav={nav}>{me ? <Outlet /> : <FindingYou />}</Shell>
}

/** `/` goes to whichever home is yours, or to the link you followed before logging in. */
export function GoHome() {
  const token = useToken()
  const { data: me } = useMe()

  if (!token) return <Navigate to="/login" replace />
  if (me) {
    const { path, wrongRole } = intendedFor(me.role)
    return <Navigate to={path} replace state={wrongRole ? { wrongRole } : null} />
  }
  return (
    <main className="mx-auto grid max-w-sm gap-4 p-4">
      <h1>FirstGear</h1>
      <FindingYou />
      <Button variant="ghost" onClick={logOut}>Log out</Button>
    </main>
  )
}

export function NotFound() {
  const loggedIn = useToken() !== null
  return (
    <main className="mx-auto grid min-h-dvh max-w-sm content-center gap-4 p-5">
      <h1>Page not found</h1>
      <p>There is nothing at this address.</p>
      <Button asChild><Link to="/">{loggedIn ? 'Go to Today' : 'Log in'}</Link></Button>
    </main>
  )
}
