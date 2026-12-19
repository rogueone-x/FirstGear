import { Brand } from '@/app/Brand'
import { ThemeToggle } from '@/app/ThemeToggle'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Input } from '@/shared/ui/input'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { useParams } from 'react-router'
import { money } from '../learner/bill'
import { labels } from '../skillLevels'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Facts, Notice } from '@/shared/ui/page'

function Summary({ data, heading }: { data: components['schemas']['SharedProgress']; heading: ReactNode }) {
  return <div className="grid gap-3 wrap-anywhere">
    {heading}
    <Facts facts={[['Next step', data.next_step], ['Lessons left', data.lessons_left], ['Balance due', money(data.balance_due_paise)]]} />
    <h3 className="border-t pt-3">Skills, weakest first</h3>
    {!data.skills.length && <p>No skills rated yet.</p>}
    <ul className="divide-y">
      {data.skills.map((skill, index) => <li className="py-2" key={index}>
        {skill.name} · {labels[skill.rating]}
      </li>)}
    </ul>
  </div>
}

export function Sharing({ data }: { data: components['schemas']['Sharing'] }) {
  const cache = useQueryClient()
  const [turningOff, setTurningOff] = useState(false)
  const copy = useMutation({ mutationFn: async (url: string) => navigator.clipboard.writeText(url) })
  const change = useMutation({
    mutationFn: async () => {
      if (data.url) await unwrap(api.DELETE('/api/learners/me/share-link'))
      else await unwrap(api.POST('/api/learners/me/share-link'))
    },
    onSuccess: async () => {
      copy.reset()
      setTurningOff(false)
      cache.removeQueries({ queryKey: ['shared'], type: 'inactive' })
      await cache.invalidateQueries({ queryKey: ['progress'] })
    },
  })
  return <div className="grid gap-4">
    <p><b>Anyone with the link</b> can see exactly this, without logging in. It shows nothing else.</p>
    <div className="rounded-lg border p-4"><Summary data={data.preview} heading={<h2>{data.preview.first_name} · Progress</h2>} /></div>
    {data.url ? <>
      <Input readOnly value={data.url} aria-label="Progress link" onFocus={(event) => event.target.select()} />
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => copy.mutate(data.url!)}>Copy link</Button>
        {!turningOff && <Button variant="outline" onClick={() => { copy.reset(); setTurningOff(true) }}>Turn off link</Button>}
      </div>
      <p role="status">{copy.isSuccess && 'Link copied.'}</p>
      {copy.isError && <ErrorMessage>Select the link and copy it yourself.</ErrorMessage>}
      {turningOff && <Notice tone="warning">
        <p>Turn off this link? Anyone who has it can no longer see your progress. A new link will have a different address.</p>
        <div className="flex flex-wrap gap-2">
          <Button disabled={change.isPending} onClick={() => change.mutate()}>Turn off link</Button>
          <Button variant="outline" onClick={() => setTurningOff(false)}>Keep link on</Button>
        </div>
      </Notice>}
    </> : <Button className="justify-self-start" disabled={change.isPending} onClick={() => change.mutate()}>Create link</Button>}
    {change.isError && <ErrorMessage>{change.error.message}</ErrorMessage>}
  </div>
}

export function SharedProgress() {
  const { token = '' } = useParams()
  const shared = useQuery({
    queryKey: ['shared', token],
    queryFn: () => unwrap(api.GET('/api/shared/{token}', { params: { path: { token } } })),
    retry: false, gcTime: 0, refetchInterval: 15_000,
  })
  // A link that was turned off shows nothing, not even what was on screen a moment ago.
  const gone = shared.error instanceof ApiError && shared.error.status >= 400 && shared.error.status < 500
  return <main className="mx-auto grid max-w-md gap-6 px-4 py-8">
    <header className="flex items-center justify-between gap-2"><Brand /><ThemeToggle /></header>
    {shared.data && !gone ? <Summary data={shared.data} heading={<h1>{shared.data.first_name} · Progress</h1>} /> : <>
      <h1>Shared progress</h1>
      {gone ? <p>This link isn’t available. Ask the learner for a new link.</p>
        : shared.isPending ? <Loading>Loading progress…</Loading>
        : <><ErrorMessage>Couldn’t load this page. Check your connection.</ErrorMessage>
          <Button variant="outline" className="justify-self-start" onClick={() => void shared.refetch()}>Try again</Button></>}
    </>}
  </main>
}
