import { useMutation } from '@tanstack/react-query'
import { Link, useLocation } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import { Input } from '@/shared/ui/input'
import { Button } from '@/shared/ui/button'
import { Label } from '@/shared/ui/label'
import { ErrorMessage } from '@/shared/ui/feedback'
import { AuthPage } from './Brand'

export function SetPassword() {
  const token = useLocation().hash.slice(1)
  const save = useMutation({
    mutationFn: (password: string) => unwrap(api.POST('/api/set-password', { body: { token, password } })),
  })
  return <AuthPage>
    {save.isSuccess ? <Link className="underline" to="/login">Password saved. Log in</Link> :
      <form className="grid gap-4" onSubmit={event => {
        event.preventDefault()
        save.mutate(String(new FormData(event.currentTarget).get('password')))
      }}>
        <h1 className="text-2xl">Set password</h1>
        <Label>New password<Input className="h-11" name="password" type="password" autoComplete="new-password" required /></Label>
        {save.isError && <ErrorMessage>{save.error.message}</ErrorMessage>}
        <Button className="h-11" disabled={save.isPending}>Set password</Button>
      </form>}
  </AuthPage>
}
