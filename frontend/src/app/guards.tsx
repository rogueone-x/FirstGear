import type { ComponentType, ReactNode } from 'react'
import { Navigate, Outlet } from 'react-router'
import type { NavItem } from '@/app/shells'
import type { Role } from '@/shared/api/client'
import { setToken, useToken } from '@/shared/session'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'

const HOME: Record<Role, string> = {
  learner: '/learner',
  instructor: '/instructor',
  office: '/office',
}

/** What to show until we know who is logged in. */
function FindingYou() {
  const me = useMe()
  if (!me.isError || me.isFetching) {
    return <Loading>Loading…</Loading>
  }
  return (
    <div className="grid gap-4">
      <ErrorMessage>{me.error.message}</ErrorMessage>
      <Button className="h-11" onClick={() => me.refetch()}>
        Try again
      </Button>
    </div>
  )
}

/**
 * One role's part of the app. Sends anyone else to their own. This is for convenience only: the
 * server checks access on every request.
 */
export function RoleSection({
  role,
  shell: Shell,
  nav,
}: {
  role: Role
  shell: ComponentType<{ nav: NavItem[]; children: ReactNode }>
  nav: NavItem[]
}) {
  const token = useToken()
  const { data: me } = useMe()

  if (!token) return <Navigate to="/login" replace />
  if (me && me.role !== role) return <Navigate to={HOME[me.role]} replace />
  return <Shell nav={nav}>{me ? <Outlet /> : <FindingYou />}</Shell>
}

/** `/` goes to whichever home is yours. */
export function GoHome() {
  const token = useToken()
  const { data: me } = useMe()

  if (!token) return <Navigate to="/login" replace />
  if (me) return <Navigate to={HOME[me.role]} replace />
  return (
    <main className="mx-auto grid max-w-sm gap-4 p-4">
      <FindingYou />
      <Button className="h-11" variant="ghost" onClick={() => setToken(null)}>
        Log out
      </Button>
    </main>
  )
}
