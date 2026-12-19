import { Card } from '@/shared/ui/card'
import { NativeSelect } from '@/shared/ui/native-select'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { FormEvent } from 'react'
import type { LicenceDates } from '@/features/learner/licenceDates'
import { TestDetails } from '@/features/learner/RtoTests'
import { StepTarget } from '@/features/learner/StepTarget'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

type Result = components['schemas']['TestResult']['result']

export function LearnerTests({ learnerId, dates }: { learnerId: string; dates: LicenceDates }) {
  const queryClient = useQueryClient()
  async function refreshTests() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['licence', learnerId] }),
      queryClient.invalidateQueries({ queryKey: ['attention'] }),
      queryClient.invalidateQueries({ queryKey: ['learners'] }),
      queryClient.invalidateQueries({ queryKey: ['office-lesson-history', learnerId] }),
      queryClient.invalidateQueries({ queryKey: ['office-day'] }),
      queryClient.invalidateQueries({ queryKey: ['learner-home'] }),
      queryClient.invalidateQueries({ queryKey: ['learner-schedule', learnerId] }),
    ])
  }

  const book = useMutation({
    mutationFn: (body: components['schemas']['BookTest']) => unwrap(api.POST(
      '/api/learners/{learner_id}/tests', { params: { path: { learner_id: learnerId } }, body },
    )),
    onSuccess: refreshTests,
  })
  const record = useMutation({
    mutationFn: ({ id, result }: { id: string; result: Result }) => unwrap(api.POST(
      '/api/tests/{test_id}/result', { params: { path: { test_id: id } }, body: { result } },
    )),
    onSuccess: refreshTests,
  })

  const pending = dates.tests.find((test) => test.kind === 'driving' && test.result === 'pending')
  const passed = dates.tests.some((test) => test.kind === 'driving' && test.result === 'passed')
  const busy = book.isPending || record.isPending

  function bookDrivingTest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    book.mutate({
      kind: 'driving',
      starts_at: `${data.get('date')}T${data.get('time')}:00+05:30`,
    })
  }

  function recordOnlineTest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const result = data.get('result')
    if (result === 'passed' || result === 'failed') {
      book.mutate({ kind: 'learners', test_on: String(data.get('date')), result })
    }
  }

  return (
    <Card asChild className="grid gap-4 p-4 sm:p-5"><section>
      <h2 className="text-lg font-semibold">Tests</h2>
      {dates.tests.map((test) => (
        <Card asChild key={test.id} className="grid gap-3 p-4 sm:p-5"><article>
          <TestDetails test={test} />
          {test.result === 'pending' && (
            <div className="mt-2 flex flex-wrap gap-2">
              <Button variant="outline" disabled={busy} onClick={() => record.mutate({ id: test.id, result: 'passed' })}>
                Record pass
              </Button>
              <Button variant="outline" disabled={busy} onClick={() => record.mutate({ id: test.id, result: 'failed' })}>
                Record fail
              </Button>
            </div>
          )}
        </article></Card>
      ))}
      {dates.tests.length === 0 && <p className="text-muted-foreground">No tests recorded yet.</p>}
      <div className="grid items-start gap-4 md:grid-cols-2">
        {dates.licence && dates.earliest_driving_test_on && !passed && !pending?.lesson && (
          <StepTarget id="book-test">
          <Card asChild key={pending?.id} className="grid gap-3 p-4 sm:p-5"><form onSubmit={bookDrivingTest}>
            <h3 className="font-semibold">{pending ? 'Reserve a car for the driving test' : 'Book a driving test'}</h3>
            <p className="text-sm text-muted-foreground">
              Enter the RTO appointment in India time. The practised car and an instructor are reserved for one hour.
            </p>
            <Label htmlFor="driving-test-date">Test date</Label>
            <Input id="driving-test-date" name="date" type="date" required
              defaultValue={pending?.test_on} readOnly={Boolean(pending)}
              min={dates.earliest_driving_test_on} max={dates.licence.expires_on} />
            <Label htmlFor="driving-test-time">Start time (IST)</Label>
            <Input id="driving-test-time" name="time" type="time" required />
            <Button type="submit" disabled={busy} className="justify-self-start">Book driving test</Button>
          </form></Card>
          </StepTarget>
        )}
        <Card asChild className="grid gap-3 p-4 sm:p-5"><form onSubmit={recordOnlineTest}>
          <h3 className="font-semibold">Record an online Learner’s Licence test</h3>
          <Label htmlFor="online-test-date">Test date</Label>
          <Input id="online-test-date" name="date" type="date" required />
          <Label htmlFor="online-test-result">Result</Label>
          <NativeSelect id="online-test-result" name="result" defaultValue="" required>
            <option value="" disabled>Select a result</option>
            <option value="passed">Passed</option>
            <option value="failed">Failed</option>
          </NativeSelect>
          <Button type="submit" disabled={busy} className="justify-self-start">Save online test</Button>
        </form></Card>
      </div>
      {(book.isError || record.isError) && (
        <p role="alert" className="text-sm text-destructive">
          {book.isError ? book.error.message : record.error?.message}
        </p>
      )}
    </section></Card>
  )
}
