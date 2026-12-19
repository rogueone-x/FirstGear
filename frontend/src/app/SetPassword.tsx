import { useMutation } from '@tanstack/react-query'
import { Link, useLocation } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import { Input } from '@/shared/ui/input'
import { Button } from '@/shared/ui/button'

export function SetPassword() {
  const token = useLocation().hash.slice(1)
  const save = useMutation({
    mutationFn: (password: string) => unwrap(api.POST('/api/set-password', { body: { token, password } })),
  })
  return <main className="mx-auto max-w-sm p-5">
    {save.isSuccess ? <Link className="underline" to="/login">Password saved. Log in</Link> :
      <form className="grid gap-4" onSubmit={event => {
        event.preventDefault()
        save.mutate(String(new FormData(event.currentTarget).get('password')))
      }}>
        <label>New password<Input name="password" type="password" autoComplete="new-password" required /></label>
        {save.isError && <p role="alert">{save.error.message}</p>}
        <Button disabled={save.isPending}>Set password</Button>
      </form>}
  </main>
}
