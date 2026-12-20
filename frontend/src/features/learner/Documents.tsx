import { useMutation } from '@tanstack/react-query'
import { cn } from 'cn'
import { Check, FileText, IdCard, Image, PenLine, type LucideIcon } from 'lucide-react'
import { useRef, useState, type PointerEvent } from 'react'
import { documentNames, joiningState, useJoining } from '@/features/learner/queries'
import { api, unwrap } from '@/shared/api/client'
import { dayAndTime } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Loaded, Notice, Refusal, Section, useChange } from '@/shared/ui/page'

type Kind = keyof typeof documentNames | 'signature'
const LIMIT = 5 * 1024 * 1024
const documentIcons = { id: IdCard, address: FileText, photo: Image }
const learnerColumns = 'grid gap-2 min-[480px]:grid-cols-[minmax(0,1fr)_auto] min-[480px]:items-center min-[480px]:gap-x-3'
const learnerAction = 'justify-self-start min-[480px]:justify-self-end'

function JoiningIcon({ icon: Icon }: { icon: LucideIcon }) {
  return <span aria-hidden className="flex shrink-0 items-center self-stretch border-r pr-3">
    <Icon className="size-5 text-muted-foreground" />
  </span>
}

function Signature({ save, busy }: { save: (file: Blob) => void; busy: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [drawn, setDrawn] = useState(false)
  function draw(event: PointerEvent<HTMLCanvasElement>) {
    const pad = event.currentTarget
    const ctx = pad.getContext('2d')!
    const bounds = pad.getBoundingClientRect()
    const x = (event.clientX - bounds.left) * pad.width / bounds.width
    const y = (event.clientY - bounds.top) * pad.height / bounds.height
    if (event.type === 'pointerdown') {
      pad.setPointerCapture(event.pointerId)
      ctx.beginPath()
      ctx.moveTo(x, y)
    } else if (pad.hasPointerCapture(event.pointerId)) {
      ctx.lineWidth = 4
      ctx.lineTo(x, y)
      ctx.stroke()
      setDrawn(true)
    }
  }
  return <>
    <canvas className="w-full touch-none rounded border bg-white" width={640} height={240}
      ref={canvas} aria-label="Signature pad. Draw with a finger, pen or mouse" onPointerDown={draw} onPointerMove={draw} />
    <div className="flex flex-wrap gap-2">
      <Button variant="outline" disabled={busy} onClick={() => {
        canvas.current!.getContext('2d')!.clearRect(0, 0, 640, 240)
        setDrawn(false)
      }}>Clear</Button>
      <Button disabled={!drawn || busy}
        onClick={() => canvas.current?.toBlob(blob => blob && save(blob))}>Sign enrolment</Button>
    </div>
  </>
}

function Preview({ file, name }: { file: Blob; name: string }) {
  return <img className="max-h-96 w-full rounded border bg-white object-contain" alt={name} ref={(node) => {
    if (!node) return
    node.src = URL.createObjectURL(file)
    return () => URL.revokeObjectURL(node.src)
  }} />
}

/** Opens a private file here, so that it never has an address to pass on. */
function ViewFile({ id, kind, name, besideSummary = false }: {
  id: string; kind: Kind; name: string; besideSummary?: boolean
}) {
  const open = useMutation({
    mutationFn: () => unwrap(api.GET('/api/learners/{learner_id}/documents/{kind}', {
      params: { path: { learner_id: id, kind } }, parseAs: 'blob',
    })),
  })
  return <>
    <Button variant="outline" className={besideSummary ? learnerAction : undefined} disabled={open.isPending} aria-expanded={open.isSuccess}
      onClick={() => open.isSuccess ? open.reset() : open.mutate()}>{open.isSuccess ? 'Hide' : 'View'} {name}</Button>
    {open.data && <div className={cn('w-full', besideSummary && 'col-span-full')}><Preview file={open.data} name={name} /></div>}
    {besideSummary
      ? open.error && <div className="col-span-full"><Refusal error={open.error} /></div>
      : <Refusal error={open.error} />}
  </>
}

function Upload({ kind, name, send, busy, besideSummary = false }: {
  kind: Kind; name: string; send: (file: File) => void; busy: boolean; besideSummary?: boolean
}) {
  const [error, setError] = useState('')
  const input = useRef<HTMLInputElement>(null)
  return <div className={cn('grid gap-1', besideSummary && learnerAction)}>
    <input ref={input} id={`upload-${kind}`} className="sr-only" tabIndex={-1} aria-hidden type="file" accept="image/jpeg,image/png"
      onChange={(event) => {
        const file = event.target.files?.[0]
        event.target.value = ''
        if (!file) return
        if (!['image/jpeg', 'image/png'].includes(file.type)) return setError('Choose a JPEG or PNG picture.')
        if (file.size > LIMIT) return setError('This picture is over 5 MB. Choose a smaller one.')
        setError('')
        send(file)
      }} />
    <Button className="justify-self-start" disabled={busy} onClick={() => input.current?.click()}>Upload {name === 'ID' ? name : name.toLowerCase()}</Button>
    {error && <p role="alert" className="text-destructive">{error}</p>}
  </div>
}

/** What joining still needs. The learner sends and signs. Office can also upload, and checks. */
export function Documents({ id, office = false, focus = '' }: { id: string; office?: boolean; focus?: string }) {
  const joining = useJoining(id)
  const path = { learner_id: id }
  const send = useChange(async ({ kind, file }: { kind: Kind; file: Blob }) => {
    const form = new FormData()
    form.append('kind', kind)
    form.append('file', file, 'upload')
    await unwrap(api.POST('/api/learners/{learner_id}/documents', { params: { path }, body: { kind, file: 'upload' }, bodySerializer: () => form }))
  })
  const check = useChange((document: string) => unwrap(api.POST('/api/documents/{document_id}/check', { params: { path: { document_id: document } } })))
  const busy = send.isPending || check.isPending

  return <Loaded query={joining} what="joining details">{(data) => {
    if (!data.course) return <p>Joining starts with a course. {office ? 'Enrol this person first.' : 'Office can enrol you.'}</p>
    const { total, missing, unchecked } = joiningState(data)
    const signed = data.signed_at
    const complete = missing === 0 && unchecked === 0
    const is = (kind: Kind) => send.variables?.kind === kind
    return <div className="grid gap-5">
      <p className={!office && complete ? 'flex items-start gap-2' : undefined}>
        {!office && complete && <Check aria-hidden className="mt-0.5 size-5 shrink-0" />}
        <span><b>{total - missing} of {total} sent or signed.</b> {complete ? 'Everything is checked.'
          : unchecked > 0 && `${unchecked} waiting for Office to check.`}</span>
      </p>
      <Section id="documents-title" title="Documents">
        {missing > 0 && <p className="text-muted-foreground">JPEG or PNG, up to 5 MB each.</p>}
        <ul className={cn('divide-y', office ? 'border-y' : 'rounded-lg border bg-card px-3')}>{(Object.keys(documentNames) as (keyof typeof documentNames)[]).map((kind) => {
          const name = documentNames[kind]
          const document = data.documents.find((row) => row.kind === kind)
          const status = !document ? 'Missing' : document.checked_at
            ? `Checked${document.checked_by ? ` by ${document.checked_by}` : ''}, ${dayAndTime(document.checked_at)}` : 'Submitted, awaiting Office check'
          return <li key={kind} aria-current={focus === kind || undefined}
            className={cn('py-3 aria-[current]:bg-muted/60', office ? 'grid gap-2 px-1' : learnerColumns)}>
            {office ? <p><b>{name}</b> · {status}</p> : <div className="flex min-w-0 items-start gap-3">
              <JoiningIcon icon={documentIcons[kind]} />
              <div className="grid min-w-0 gap-0.5">
                <h3>{name}</h3>
                <p className="text-[.8125rem] text-muted-foreground">{status}</p>
              </div>
            </div>}
            <div className={office ? 'flex flex-wrap gap-2' : 'contents'}>
              {document ? <>
                <ViewFile key={document.id} id={id} kind={kind} name={name} besideSummary={!office} />
                {office && !document.checked_at && <Button disabled={busy} onClick={() => check.mutate(document.id)}>Mark checked<span className="sr-only"> {name}</span></Button>}
              </> : <Upload kind={kind} name={name} busy={busy} send={(file) => send.mutate({ kind, file })} besideSummary={!office} />}
            </div>
            {is(kind) && send.isPending && <p role="status" className="col-span-full">Uploading {name}…</p>}
            {is(kind) && send.isSuccess && <p role="status" className="col-span-full">{name} submitted. Office checks it next.</p>}
            {is(kind) && send.error && <div className="col-span-full"><Refusal error={send.error} /></div>}
            {check.variables === document?.id && <Refusal error={check.error} />}
          </li>
        })}</ul>
      </Section>
      {signed && !office ? <section aria-labelledby="sign" className={cn(learnerColumns, 'rounded-lg border bg-card p-3')}>
        <div className="flex min-w-0 items-start gap-3">
          <JoiningIcon icon={Check} />
          <div className="grid min-w-0 gap-1">
            <h2 id="sign" tabIndex={-1} className="scroll-mt-(--content-scroll-offset)">Enrolment signed</h2>
            <p>Course: <b>{data.course}</b></p>
            <p role="status" className="text-[.8125rem] text-muted-foreground">Signed {dayAndTime(signed)}.</p>
          </div>
        </div>
        <ViewFile id={id} kind="signature" name="signature" besideSummary />
      </section> : <Section id="sign" title={office ? (signed ? 'Enrolment signed' : 'Review and sign')
        : <span className="flex items-center gap-2"><PenLine aria-hidden className="size-4 shrink-0 text-muted-foreground" />Review and sign</span>}
        className={!office ? 'rounded-lg border bg-card p-3' : undefined}>
        <p>Course: <b>{data.course}</b></p>
        {signed ? <><p role="status">Signed {dayAndTime(signed)}.</p><div className="flex flex-wrap gap-2"><ViewFile id={id} kind="signature" name="signature" /></div></>
          : office ? <p>Not signed yet. Only the learner can sign, from their own account. If they can’t draw a signature, arrange help with them directly. Nobody signs for them.</p>
          : <>
            <p>Sign below with a finger, pen or mouse to join this course. Your signature is saved with your enrolment.</p>
            <Signature busy={busy} save={(file) => send.mutate({ kind: 'signature', file })} />
            {is('signature') && <Refusal error={send.error} />}
            <Notice><p><b>Can’t draw a signature?</b> Contact Office, who will arrange help with you in person. Asking for help doesn’t sign anything, and your enrolment stays unsigned until you sign it yourself. Your lessons and held times aren’t affected by asking.</p></Notice>
          </>}
      </Section>}
    </div>
  }}</Loaded>
}
