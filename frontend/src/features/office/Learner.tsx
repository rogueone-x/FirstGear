import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { ArrowLeft, Receipt } from 'lucide-react'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Card } from '@/shared/ui/card'
import { Tracks } from '../Tracks'
import { labels } from '../skillLevels'
import { BillCard } from '../learner/BillCard'
import { useBill } from '../learner/bill'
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
  const bill = useBill(learnerId)
  const summary = useQuery({
    queryKey: ['learners', 'summary', learnerId],
    queryFn: () => unwrap(api.GET('/api/learners', { params: { query: { learner_id: Number(learnerId) } } })),
    refetchInterval: 15_000,
  })
  const row = summary.data?.[0]

  return (
    <div className="mx-auto grid max-w-4xl gap-4">
      <Button asChild variant="ghost" className="justify-self-start"><Link to="/office/learners"><ArrowLeft />Back to learners</Link></Button>
      <Card asChild className="gap-4 p-5"><header>
        <div>
          <h1>{profile.data?.name ?? 'Learner'}</h1>
          {profile.data && <p className="text-muted-foreground">{profile.data.phone}</p>}
        </div>
        {summary.error && <ErrorMessage>{summary.error.message}</ErrorMessage>}
        {row && <><Badge variant="secondary">{row.course}</Badge><Tracks tracks={row.tracks} /></>}
        {row?.next_step && <p className="rounded-lg bg-muted p-3"><strong>Next step:</strong> {row.next_step.title} · {row.next_step.detail}</p>}
      </header></Card>
      <h2 className="text-lg font-semibold">Lessons</h2>
      <DraftedSchedule key={`draft-${learnerId}`} learnerId={learnerId} draft={draft} />
      {history.data?.upcoming.map(lesson => <LessonCard key={lesson.id} lesson={lesson} />)}
      {history.data?.upcoming.length === 0 && <p>No upcoming lessons.</p>}
      <h2 className="text-lg font-semibold">Progress</h2>
      {progress.data?.skills.map(skill => <p key={skill.id}>{skill.name}: {labels[skill.rating!]}</p>)}
      {progress.data?.notes.map(note => <p key={note.starts_at}>{note.instructor}: {note.note}</p>)}
      {progress.isError && <ErrorMessage>{progress.error.message}</ErrorMessage>}
      {progress.data && <Checklist items={progress.data.checklist} editable />}
      <TestReady id={learnerId} />
      {(profile.isPending || licence.isPending) && <Loading>Loading learner…</Loading>}
      {profile.isError && <LicenceLoadError message={profile.error.message} retry={() => void profile.refetch()} />}
      {profile.data && <PreferencesEditor key={`preferences-${profile.data.id}`} profile={profile.data} />}
      <Documents key={`documents-${learnerId}`} id={learnerId} office />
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
          {licence.data.reminders.some((reminder) => reminder.failed) && (
            <p role="status" className="rounded-lg border p-4 text-destructive">
              A licence reminder could not be delivered. Check the learner’s email and SMTP settings. The reminder service will retry automatically.
            </p>
          )}
        </>
      )}
      <Button asChild variant="outline" className="justify-self-start">
        <Link to={`/office/learners/${learnerId}/bill`}><Receipt />View bill and payments</Link>
      </Button>
      {bill.error && <ErrorMessage>{bill.error.message}</ErrorMessage>}
      {bill.data && <BillCard bill={bill.data} />}
      <h2 className="text-lg font-semibold">Lesson history</h2>
      {history.isError && <ErrorMessage>Could not load lesson history. {history.error.message}</ErrorMessage>}
      {history.data?.past.map(lesson => <LessonCard key={lesson.id} lesson={lesson} />)}
      {history.data?.past.length === 0 && <p>No past lessons.</p>}
    </div>
  )
}
