import { Card } from '@/shared/ui/card'
import { lessonTime } from '@/features/learner/lessonTime'
import { plainDate } from '@/features/learner/licenceDates'
import type { components } from '@/shared/api/schema'

export type RtoTest = components['schemas']['RTOTest']

const resultLabel: Record<RtoTest['result'], string> = {
  pending: 'Result pending',
  passed: 'Passed',
  failed: 'Failed',
}

export function TestDetails({ test }: { test: RtoTest }) {
  const cancelled = test.lesson?.status === 'cancelled_by_school'
    || test.lesson?.status === 'cancelled_by_learner'
  return (
    <>
      <h3 className="font-semibold">
        {test.kind === 'driving' ? 'Driving test' : 'Online Learner’s Licence test'} · Attempt {test.attempt}
      </h3>
      {test.lesson ? (
        <p>
          <time dateTime={test.lesson.starts_at}>{lessonTime(test.lesson.starts_at, test.lesson.ends_at)}</time>
          {cancelled ? ' · Car reservation cancelled' : ` · ${test.lesson.vehicle.name} · ${test.lesson.instructor.name}`}
        </p>
      ) : (
        <p>
          <time dateTime={test.test_on}>{plainDate(test.test_on)}</time>
          {test.kind === 'driving' && ' · No car reservation on record'}
        </p>
      )}
      <p>{resultLabel[test.result]}</p>
    </>
  )
}

export function RtoTests({ tests }: { tests: RtoTest[] }) {
  return (
    <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
      <h2 className="text-lg font-semibold">Tests</h2>
      {tests.length === 0 && <p className="text-muted-foreground">No tests recorded yet.</p>}
      {tests.map((test) => <div key={test.id} className="grid gap-1"><TestDetails test={test} /></div>)}
    </section></Card>
  )
}
