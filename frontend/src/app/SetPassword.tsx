import { useMutation } from '@tanstack/react-query'
import { Link, useLocation } from 'react-router'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Outcome, Refusal } from '@/shared/ui/page'
import { AuthPage } from './Brand'

const logIn = <Button asChild variant="outline"><Link to="/login">Log in</Link></Button>

export function SetPassword() {
  const token = useLocation().hash.slice(1)
  const save = useMutation({
    mutationFn: (password: string) => unwrap(api.POST('/api/set-password', { body: { token, password } })),
  })
  const unusable = save.error instanceof ApiError && save.error.field === 'token'

  if (save.isSuccess) {
    return <AuthPage><h1>You’re ready</h1>
      <Outcome title="Password set">Log in with your email and new password.</Outcome>
      <Button asChild><Link to="/login">Log in</Link></Button>
    </AuthPage>
  }
  if (!token || unusable) {
    return <AuthPage>
      <h1>{unusable ? 'This invitation can’t be used' : 'Open your invitation'}</h1>
      {unusable
        ? <p role="alert">It has expired, been used already, or been replaced by a newer one. Your enrolment isn’t affected. Ask Office for a new invitation.</p>
        : <p>Open the link from FirstGear in your email, or ask Office for a new invitation.</p>}
      {logIn}
    </AuthPage>
  }
  return <AuthPage>
    <form className="grid gap-4" onSubmit={(event) => {
      event.preventDefault()
      save.mutate(String(new FormData(event.currentTarget).get('password')))
    }}>
      <h1>Set password</h1>
      <div className="grid gap-2">
        <Label htmlFor="new-password">New password</Label>
        <Input id="new-password" className="h-11" name="password" type="password" autoComplete="new-password"
          minLength={8} required aria-describedby="password-help" aria-invalid={save.isError} />
        <p id="password-help" className="text-sm text-muted-foreground">
          At least 8 characters. Avoid common passwords, and ones made only of numbers.
        </p>
      </div>
      <Refusal error={save.error} />
      <Button className="h-11" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Set password'}</Button>
    </form>
  </AuthPage>
}
