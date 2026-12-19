import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Navigate } from 'react-router'
import { z } from 'zod'
import { api, unwrap } from '@/shared/api/client'
import { setToken, useToken } from '@/shared/session'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

const schema = z.object({
  email: z.string().trim().pipe(z.email('Enter your email, like name@example.com.')),
  password: z.string().min(1, 'Enter your password.'),
})
type Login = z.infer<typeof schema>

export function LoginPage() {
  const token = useToken()
  const { register, handleSubmit, formState } = useForm<Login>({
    resolver: zodResolver(schema),
    defaultValues: { email: '', password: '' },
  })
  const { errors } = formState
  const login = useMutation({
    mutationFn: (body: Login) => unwrap(api.POST('/api/login', { body })),
    onSuccess: ({ token }) => setToken(token),
  })

  if (token) return <Navigate to="/" replace />

  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center p-4">
      <h1 className="text-2xl font-semibold">Log in to FirstGear</h1>
      <form
        noValidate
        className="mt-6 grid gap-4"
        onSubmit={handleSubmit((values) => login.mutate(values))}
      >
        <div className="grid gap-2">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            autoComplete="username"
            className="h-11"
            aria-invalid={Boolean(errors.email)}
            aria-describedby="email-error"
            {...register('email')}
          />
          <p id="email-error" className="text-sm text-destructive empty:hidden">
            {errors.email?.message}
          </p>
        </div>
        <div className="grid gap-2">
          <Label htmlFor="password">Password</Label>
          <Input
            id="password"
            type="password"
            autoComplete="current-password"
            className="h-11"
            aria-invalid={Boolean(errors.password)}
            aria-describedby="password-error"
            {...register('password')}
          />
          <p id="password-error" className="text-sm text-destructive empty:hidden">
            {errors.password?.message}
          </p>
        </div>
        <p role="alert" className="text-sm text-destructive empty:hidden">
          {login.error?.message}
        </p>
        <Button type="submit" className="h-11 text-base" disabled={login.isPending}>
          {login.isPending ? 'Logging in…' : 'Log in'}
        </Button>
      </form>
    </main>
  )
}
