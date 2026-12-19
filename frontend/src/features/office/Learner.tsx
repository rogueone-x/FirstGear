import { Documents } from '@/features/learner/Documents'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'
import { useDraft } from '@/features/learner/courseDraft'
import { DraftedSchedule } from '@/features/learner/DraftedSchedule'
import { useLearnerProfile } from '@/features/learner/learnerProfile'
import { LessonCard } from '@/features/learner/LessonCard'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { LicenceDatesCard, LicenceLoadError } from '@/features/learner/LicenceDatesCard'
import { PreferencesEditor } from '@/features/learner/Preferences'
import { Checklist } from '@/features/learner/Progress'
import { useProgress } from '@/features/learner/useProgress'
import { TestReady } from '../TestReady'
import { LearnerTests } from '@/features/office/LearnerTests'
import { RecordLicence } from '@/features/office/RecordLicence'
import { api, unwrap } from '@/shared/api/client'

export function Learner() {
  const { learnerId = '' } = useParams<{ learnerId: string }>()
  const profile = useLearnerProfile(learnerId)
  const progress = useProgress(learnerId)
  const licence = useLicenceDates(learnerId)
  const draft = useDraft(learnerId)
  const history = useQuery({
    queryKey: ['office-lesson-history', learnerId],
    queryFn: () => unwrap(api.GET('/api/learners/{learner_id}/lessons', {
      params: { path: { learner_id: learnerId } },
    })),
    enabled: Boolean(learnerId),
  })
  const trial = history.data &&
    [...history.data.upcoming, ...history.data.past].find((lesson) => lesson.kind === 'trial')

  return (
    <div className="mx-auto grid max-w-4xl gap-4">
      <Link className="justify-self-start py-2 text-primary underline" to="/office/learners">Back to learners</Link>
      <h1 className="text-2xl font-semibold">{profile.data?.name ?? 'Learner'}</h1>
      {learnerId && <Link className="justify-self-start py-2 text-primary underline" to={`/office/learners/${learnerId}/bill`}>View bill and payments</Link>}
      {profile.data && <p className="text-muted-foreground">{profile.data.phone}</p>}
      {progress.isError && <p role="alert">{progress.error.message}</p>}
      {progress.data && <Checklist items={progress.data.checklist} editable />}
      <TestReady id={learnerId} />
      {(profile.isPending || licence.isPending) && <p role="status">Loading learner…</p>}
      {profile.isError && <LicenceLoadError message={profile.error.message} retry={() => void profile.refetch()} />}
      {profile.data && <PreferencesEditor key={profile.data.id} profile={profile.data} />}
      <Documents key={learnerId} id={learnerId} office />
      {licence.isError && <LicenceLoadError message={licence.error.message} retry={() => void licence.refetch()} />}
      {profile.data && licence.data && learnerId && (
        <>
          <div className="grid items-start gap-4 md:grid-cols-2">
            <LicenceDatesCard dates={licence.data} />
            <RecordLicence key={`${learnerId}-${licence.data.has_licence_track}`} learnerId={learnerId} dates={licence.data} />
          </div>
          {licence.data.has_licence_track && (
            <LearnerTests key={learnerId} learnerId={learnerId} dates={licence.data} />
          )}
          <DraftedSchedule key={learnerId} learnerId={learnerId} draft={draft} />
          {licence.data.reminders.some((reminder) => reminder.failed) && (
            <p role="status" className="rounded-lg border p-4 text-destructive">
              A licence reminder could not be delivered. Check the learner’s email and SMTP settings. The reminder service will retry automatically.
            </p>
          )}
        </>
      )}
      {history.isError && <p role="alert">Could not load lesson history. {history.error.message}</p>}
      {trial && (
        <section className="grid gap-2">
          <h2 className="text-lg font-semibold">Lesson history</h2>
          <LessonCard lesson={trial} />
        </section>
      )}
    </div>
  )
}
