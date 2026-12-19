import { ErrorMessage } from '@/shared/ui/feedback'
import { useQuery } from '@tanstack/react-query'
import { useId, useRef, useState } from 'react'
import { Link } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import { SearchIcon } from 'lucide-react'
import { Input } from '@/shared/ui/input'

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
  return <div className="relative order-1 w-full sm:order-none sm:ml-auto sm:w-64 sm:[&+button]:ml-0" onKeyDown={event => {
    if (event.key === 'Escape' && q) {
      event.preventDefault()
      input.current?.focus()
      setValue('')
    }
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return
    const links = Array.from(results.current?.querySelectorAll('a') ?? [])
    if (links.length === 0) return
    event.preventDefault()
    const focused = links.findIndex(link => link === event.target)
    const next = event.key === 'ArrowDown'
      ? Math.min(focused + 1, links.length - 1)
      : focused === -1 ? links.length - 1 : focused - 1
    if (next < 0) input.current?.focus()
    else links[next]?.focus()
  }}
    onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setValue('') }}>
    <SearchIcon aria-hidden className="absolute top-3 left-3 size-4 text-muted-foreground" />
    <Input ref={input} aria-controls={q ? resultsId : undefined}
      className="h-10 bg-muted/50 pl-9" type="search" maxLength={100}
      aria-label="Find by name or phone" placeholder="Name or phone" value={value} onChange={e => setValue(e.target.value)} />
    {q && <div id={resultsId} ref={results}
      className="absolute z-50 mt-2 grid max-h-72 w-full overflow-auto rounded-lg border bg-popover p-2 shadow-md">
      {error ? <ErrorMessage>{error.message}</ErrorMessage> : !data ? <p role="status" className="p-3">Searching…</p> : data.length === 0
        ? <Link className="rounded-md p-3 text-primary underline hover:bg-muted focus-visible:bg-muted" onClick={() => setValue('')} to="/office/learners/enquiries/new">No match · Record a new Enquiry</Link>
        : data.map(person => <Link key={person.id} className="rounded-md p-3 hover:bg-muted focus-visible:bg-muted" onClick={() => setValue('')}
          to={`/office/learners/${person.enrolled ? '' : 'enquiries/'}${person.id}`}>{person.name} · {person.phone}</Link>)}
    </div>}
  </div>
}
