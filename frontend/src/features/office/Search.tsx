import { ErrorMessage } from '@/shared/ui/feedback'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import { SearchIcon } from 'lucide-react'
import { Input } from '@/shared/ui/input'

export function Search() {
  const [value, setValue] = useState('')
  const q = value.trim()
  const { data, error } = useQuery({
    queryKey: ['office-search', q], enabled: !!q,
    queryFn: ({ signal }) => unwrap(api.GET('/api/search', { params: { query: { q } }, signal })),
  })
  return <div className="relative order-1 w-full sm:order-none sm:ml-auto sm:w-64 sm:[&+button]:ml-0" onKeyDown={e => { if (e.key === 'Escape') setValue('') }}
    onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setValue('') }}>
    <SearchIcon aria-hidden className="absolute top-3 left-3 size-4 text-muted-foreground" />
    <Input className="h-10 bg-muted/50 pl-9" type="search" maxLength={100}
      aria-label="Find by name or phone" placeholder="Name or phone" value={value} onChange={e => setValue(e.target.value)} />
    {q && <div className="absolute z-50 mt-2 grid max-h-72 w-full overflow-auto rounded-lg border bg-popover p-2 shadow-md">
      {error ? <ErrorMessage>{error.message}</ErrorMessage> : !data ? 'Searching…' : data.length === 0
        ? <Link className="p-3 text-primary underline" onClick={() => setValue('')} to="/office/learners/enquiries/new">No match · Record a new Enquiry</Link>
        : data.map(person => <Link key={person.id} className="p-3 hover:bg-muted" onClick={() => setValue('')}
          to={`/office/learners/${person.enrolled ? '' : 'enquiries/'}${person.id}`}>{person.name} · {person.phone}</Link>)}
    </div>}
  </div>
}
