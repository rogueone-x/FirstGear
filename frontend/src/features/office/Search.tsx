import { useQuery } from '@tanstack/react-query'
import { SearchIcon } from 'lucide-react'
import { useId, useRef, useState } from 'react'
import { Link } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import { ErrorMessage } from '@/shared/ui/feedback'
import { Input } from '@/shared/ui/input'

/** Finds a learner or an enquiry from any Office page. Staff and vehicles are found in their own lists. */
export function Search() {
  const [value, setValue] = useState('')
  const input = useRef<HTMLInputElement>(null)
  const results = useRef<HTMLDivElement>(null)
  const resultsId = useId()
  const q = value.trim()
  const { data, error } = useQuery({
    queryKey: ['office-search', q], enabled: !!q,
    queryFn: ({ signal }) => unwrap(api.GET('/api/search', { params: { query: { q } }, signal })),
  })
  const close = () => setValue('')
  const row = 'flex min-h-11 items-center rounded-md px-3 py-2 hover:bg-muted focus-visible:bg-muted'
  return <div role="search" aria-label="Find a person" className="relative order-1 w-full sm:order-none sm:ml-auto sm:w-64 sm:[&+button]:ml-0" onKeyDown={(event) => {
    if (event.key === 'Escape' && q) {
      event.preventDefault()
      input.current?.focus()
      close()
    }
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return
    const links = Array.from(results.current?.querySelectorAll('a') ?? [])
    if (links.length === 0) return
    event.preventDefault()
    const focused = links.findIndex((link) => link === event.target)
    const next = event.key === 'ArrowDown'
      ? Math.min(focused + 1, links.length - 1)
      : focused === -1 ? links.length - 1 : focused - 1
    if (next < 0) input.current?.focus()
    else links[next]?.focus()
  }}
    onBlur={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) close() }}>
    <SearchIcon aria-hidden className="absolute top-3 left-3 size-4 text-muted-foreground" />
    <Input ref={input} aria-controls={q ? resultsId : undefined}
      className="h-10 bg-muted/50 pl-9" type="search" maxLength={100}
      aria-label="Find a person by name or phone" placeholder="Find a person" value={value} onChange={(event) => setValue(event.target.value)} />
    {q && <div id={resultsId} ref={results}
      className="absolute z-50 mt-2 grid max-h-72 w-full overflow-auto rounded-lg border bg-popover p-2 shadow-md">
      {error ? <ErrorMessage>Couldn’t search. {error.message}</ErrorMessage> : !data ? <p role="status" className="p-3">Searching…</p> : data.length === 0
        ? <><p role="status" className="px-3 pt-2">No learner or enquiry matches.</p>
          <Link className={`${row} text-primary underline`} onClick={close} state={{ prefill: q }} to="/office/learners/enquiries/new">New enquiry</Link></>
        : data.map((person) => <Link key={person.id} className={row} onClick={close}
          to={`/office/learners/${person.enrolled ? '' : 'enquiries/'}${person.id}`}>
          <span>{person.name} <span className="text-muted-foreground tabular-nums">· {person.phone} · {person.enrolled ? 'Learner' : 'Enquiry'}</span></span></Link>)}
    </div>}
  </div>
}
