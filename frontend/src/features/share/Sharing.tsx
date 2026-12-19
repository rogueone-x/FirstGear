import { Badge } from '@/shared/ui/badge'
import { Brand } from '@/app/Brand'
import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Input } from '@/shared/ui/input'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useParams } from 'react-router'
import { money } from '../learner/bill'
import { labels } from '../skillLevels'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'

function Summary({ data }: { data: components['schemas']['SharedProgress'] }) {
  return <Card className="gap-3 p-5 wrap-anywhere">
    <h2 className="break-words text-lg font-semibold">{data.first_name} · Progress</h2>
    <p>Next step: {data.next_step}</p>
    <p>Lessons left: {data.lessons_left}</p>
    <p>Balance due: {money(data.balance_due_paise)}</p>
    <h3 className="border-t pt-4">Skills</h3>
    {!data.skills.length && <p>No skills rated yet.</p>}
    <ul className="divide-y">
      {data.skills.map((skill, index) => <li className="py-2" key={index}>
        {skill.name} · <Badge variant="secondary">{labels[skill.rating]}</Badge>
      </li>)}
    </ul>
  </Card>
}

export function Sharing({ data }: { data: components['schemas']['Sharing'] }) {
  const cache = useQueryClient()
  const copy = useMutation({ mutationFn: async (url: string) => navigator.clipboard.writeText(url) })
  const change = useMutation({
    mutationFn: async () => {
      if (data.url) await unwrap(api.DELETE('/api/learners/me/share-link'))
      else await unwrap(api.POST('/api/learners/me/share-link'))
    },
    onSuccess: async () => {
      copy.reset()
      cache.removeQueries({ queryKey: ['shared'], type: 'inactive' })
      await cache.invalidateQueries({ queryKey: ['progress'] })
    },
  })
  return <Card asChild className="grid min-w-0 gap-3 p-4 sm:p-5"><section>
    <h2 className="font-semibold">Share progress</h2>
    <p>Anyone with the link can see your first name, next step, skill ratings, lessons left and balance due without logging in. Here’s what they’ll see:</p>
    <Summary data={data.preview} />
    {data.url && <>
      <Input readOnly value={data.url}
        aria-label="Progress link" onFocus={event => event.target.select()} />
      <Button className="min-h-11" onClick={() => copy.mutate(data.url!)}>{copy.isSuccess ? 'Copied' : 'Copy link'}</Button>
      {copy.isError && <ErrorMessage>Select the link and copy it manually.</ErrorMessage>}
    </>}
    <Button variant={data.url ? "outline" : "default"} className="min-h-11" disabled={change.isPending} onClick={() => change.mutate()}>
      {data.url ? 'Turn off link' : 'Create link'}
    </Button>
    {change.isError && <ErrorMessage>{change.error.message}</ErrorMessage>}
  </section></Card>
}

export function SharedProgress() {
  const { token = '' } = useParams()
  const shared = useQuery({
    queryKey: ['shared', token],
    queryFn: () => unwrap(api.GET('/api/shared/{token}', { params: { path: { token } } })),
    retry: false, gcTime: 0, refetchInterval: 15_000,
  })
  return <main className="mx-auto grid max-w-md gap-6 px-4 py-8">
    <h1><Brand /></h1>
    {shared.isPending ? <Loading>Loading progress…</Loading> : shared.isError
      ? <ErrorMessage>{shared.error.message}</ErrorMessage> : <Summary data={shared.data} />}
  </main>
}
