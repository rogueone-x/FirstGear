import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { api, unwrap } from '@/shared/api/client'

export function Search() {
  const [value, setValue] = useState('')
  const q = value.trim()
  const { data, error } = useQuery({
    queryKey: ['office-search', q], enabled: !!q,
    queryFn: ({ signal }) => unwrap(api.GET('/api/search', { params: { query: { q } }, signal })),
  })
  return <div className="relative" onKeyDown={e => { if (e.key === 'Escape') setValue('') }}
    onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setValue('') }}>
    <input className="h-11 rounded border px-3" type="search" maxLength={100}
      aria-label="Find by name or phone" placeholder="Name or phone" value={value} onChange={e => setValue(e.target.value)} />
    {q && <div className="absolute z-50 grid max-h-72 w-72 overflow-auto rounded border bg-background p-2 shadow">
      {error ? <p role="alert">{error.message}</p> : !data ? 'Searching…' : data.length === 0
        ? <Link className="p-3 text-primary underline" onClick={() => setValue('')} to="/office/learners/enquiries/new">No match · Record a new Enquiry</Link>
        : data.map(person => <Link key={person.id} className="p-3 hover:bg-muted" onClick={() => setValue('')}
          to={`/office/learners/${person.enrolled ? '' : 'enquiries/'}${person.id}`}>{person.name} · {person.phone}</Link>)}
    </div>}
  </div>
}
