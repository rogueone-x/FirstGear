import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Link, Navigate } from 'react-router'
import { z } from 'zod'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { useToken } from '@/shared/session'
import { Button } from '@/shared/ui/button'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { NativeSelect } from '@/shared/ui/native-select'
import { Outcome, Refusal } from '@/shared/ui/page'
import { AuthPage } from './Brand'

const schema = z.object({
  name: z.string().trim().min(1, 'Enter your name.').max(100, 'Use 100 characters or fewer.'),
  phone: z.string().trim().min(1, 'Enter your phone number.').max(32, 'Enter a valid Indian phone number.'),
  wants: z.enum(['car', 'scooter', 'both'], 'Choose a car, a scooter or both.'),
  self_reported_licence_status: z.enum(['none', 'learners', 'full'], 'Choose the licence you have now.'),
  email: z.union([z.literal(''), z.email('Enter an email like name@example.com, or leave this empty.')]),
  homepage: z.string(),
})
type Values = z.input<typeof schema>
type Details = z.output<typeof schema>

/** Where someone new asks to be called. It makes an enquiry, not a login. */
export function JoinPage() {
  const token = useToken()
  const { register, handleSubmit, setError, formState: { errors } } = useForm<Values, unknown, Details>({
    resolver: zodResolver(schema),
    defaultValues: { name: '', phone: '', email: '', homepage: '' },
  })
  const join = useMutation({
    mutationFn: (body: Details) => unwrap(api.POST('/api/join', { body })),
    onError(error) {
      const field = error instanceof ApiError && error.field
      if (field && field in schema.shape) setError(field as keyof Values, { message: error.message }, { shouldFocus: true })
    },
  })

  if (token) return <Navigate to="/" replace />
  if (join.isSuccess) {
    return (
      <AuthPage>
        <h1 className="text-2xl font-semibold">Join FirstGear</h1>
        <Outcome title={`Thanks, ${join.variables.name.split(/\s+/)[0]}`}>
          <p>We’ll call you within 24 hours on the number you gave.</p>
        </Outcome>
      </AuthPage>
    )
  }
  const besideField = join.error instanceof ApiError && join.error.field && join.error.field in schema.shape

  return (
    <AuthPage>
      <div className="grid gap-1">
        <h1 className="text-2xl font-semibold">Join FirstGear</h1>
        <p className="text-muted-foreground">Tell us how to reach you, and we’ll call to help you choose a course.</p>
      </div>
      <form noValidate className="grid gap-5" onSubmit={handleSubmit((values) => { if (!join.isPending) join.mutate(values) })}>
        <Field label="Name" error={errors.name?.message}>{(control) =>
          <Input {...control} autoComplete="name" className="h-11" {...register('name')} />}</Field>
        <Field label="Phone" error={errors.phone?.message}>{(control) =>
          <Input {...control} type="tel" autoComplete="tel" className="h-11" {...register('phone')} />}</Field>
        <Field label="I want to learn" error={errors.wants?.message}>{(control) =>
          <NativeSelect {...control} className="[&_select]:h-11" defaultValue="" {...register('wants')}>
            <option value="" disabled>Choose</option>
            <option value="car">Car</option>
            <option value="scooter">Scooter</option>
            <option value="both">Both</option>
          </NativeSelect>}</Field>
        <Field label="Licence you have now" error={errors.self_reported_licence_status?.message}>{(control) =>
          <NativeSelect {...control} className="[&_select]:h-11" defaultValue="" {...register('self_reported_licence_status')}>
            <option value="" disabled>Choose</option>
            <option value="none">No licence</option>
            <option value="learners">Learner’s Licence</option>
            <option value="full">Full licence</option>
          </NativeSelect>}</Field>
        <Field label="Email (optional)" error={errors.email?.message}>{(control) =>
          <Input {...control} type="email" autoComplete="email" className="h-11" {...register('email')} />}</Field>
        {/* Only bots see this one, and what they send is discarded. */}
        <div aria-hidden className="absolute -left-[9999px]">
          <label>Leave this empty<input tabIndex={-1} autoComplete="off" {...register('homepage')} /></label>
        </div>
        {!besideField && <Refusal error={join.error} />}
        <p className="text-sm text-muted-foreground">We’ll use these details only to contact you about driving lessons.</p>
        <Button type="submit" className="h-11 text-base" disabled={join.isPending}>
          {join.isPending ? 'Sending…' : 'Ask us to call'}
        </Button>
      </form>
      <p className="text-sm text-muted-foreground">
        Already a learner? <Link className="text-primary underline" to="/login">Log in</Link>
      </p>
    </AuthPage>
  )
}
