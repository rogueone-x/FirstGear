import { Loading } from '@/shared/ui/feedback'
import { Documents } from './Documents'
import { StepTarget } from './StepTarget'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { LicenceDatesCard, LicenceLoadError } from '@/features/learner/LicenceDatesCard'
import { RtoTests } from '@/features/learner/RtoTests'
import { useMe } from '@/shared/useMe'

export function Licence() {
  const { data: me } = useMe()
  const licence = useLicenceDates(me?.learner?.id)
  const bill = useBill(me?.learner?.id)

  return (
    <div className="grid gap-4">
      <div className="grid gap-4 print:hidden">
        <h1>Licence & Bill</h1>
        {me?.learner && <Documents id={me.learner.id} />}
        {licence.isPending && <Loading>Loading licence dates…</Loading>}
        {licence.isError && <LicenceLoadError message={licence.error.message} retry={() => void licence.refetch()} />}
        {licence.data && <LicenceDatesCard dates={licence.data} />}
        {licence.data?.has_licence_track && <StepTarget id="tests"><RtoTests tests={licence.data.tests} /></StepTarget>}
      </div>
      {bill.isPending && <Loading>Loading bill…</Loading>}
      {bill.isError && <LicenceLoadError message={bill.error.message} retry={() => void bill.refetch()} />}
      {bill.data && <StepTarget id="bill"><BillCard bill={bill.data} /></StepTarget>}
    </div>
  )
}
import { BillCard } from '@/features/learner/BillCard'
import { useBill } from '@/features/learner/bill'
