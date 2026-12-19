import { Badge } from '@/shared/ui/badge'
import { Card } from '@/shared/ui/card'
import { ErrorMessage } from '@/shared/ui/feedback'
import { Input } from '@/shared/ui/input'
import { StepTarget } from './StepTarget'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef, useState, type PointerEvent } from 'react'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

const labels = { id: 'ID', address: 'Address proof', photo: 'Photo', signature: 'Signature' }
type Kind = keyof typeof labels

function Signature({ save }: { save: (file: Blob) => void }) {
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
      ref={canvas} aria-label="Draw signature" onPointerDown={draw} onPointerMove={draw} />
    <div className="flex gap-2">
      <Button className="h-11" variant="outline" onClick={() => {
        canvas.current!.getContext('2d')!.clearRect(0, 0, 640, 240)
        setDrawn(false)
      }}>Clear</Button>
      <Button className="h-11" disabled={!drawn}
        onClick={() => canvas.current?.toBlob(blob => blob && save(blob))}>Sign enrolment</Button>
    </div>
  </>
}

export function Documents({ id, office = false }: { id: string; office?: boolean }) {
  const client = useQueryClient()
  const queryKey = ['documents', id]
  const params = { path: { learner_id: id } }
  const path = '/api/learners/{learner_id}/documents'
  const joining = useQuery({ queryKey, queryFn: () => unwrap(api.GET(path, { params })) })
  const change = useMutation({
    mutationFn: async (action: { kind: Kind; file: Blob } | { check: string }) => {
      if ('check' in action) {
        await unwrap(api.POST('/api/documents/{document_id}/check', { params: { path: { document_id: action.check } } }))
        return
      }
      const form = new FormData()
      form.append('kind', action.kind)
      form.append('file', action.file, 'upload')
      await unwrap(api.POST(path, { params, body: { kind: action.kind, file: 'upload' }, bodySerializer: () => form }))
    },
    onSuccess: () => Promise.all([client.invalidateQueries({ queryKey }), client.invalidateQueries({ queryKey: ['learner-home'] })]),
  })
  const open = useMutation({
    mutationFn: (kind: Kind) => unwrap(api.GET('/api/learners/{learner_id}/documents/{kind}', {
      params: { path: { learner_id: id, kind } }, parseAs: 'blob',
    })),
  })
  if (joining.isError) return <ErrorMessage>{joining.error.message}</ErrorMessage>
  if (!joining.data?.course) return null
  const { documents, signed_at, course } = joining.data
  return <StepTarget id="joining"><Card asChild className="grid min-w-0 gap-3 p-4 sm:p-5"><fieldset disabled={change.isPending}>
    <legend className="float-left w-full text-lg font-semibold tracking-tight">Joining · {course}</legend>
    {documents.length < 3 && <p>JPEG or PNG, up to 5 MB and 30 megapixels.</p>}
    {(Object.keys(labels) as Kind[]).map(kind => {
      const doc = documents.find(d => d.kind === kind)
      const signed = kind === 'signature' && signed_at
      const upload = change.variables
      const changingThisDocument = upload && ('kind' in upload ? upload.kind === kind : upload.check === doc?.id)
      const openingThisDocument = open.variables === kind
      return <div key={kind} className="grid min-w-0 gap-2 border-t pt-4">
        <b>{labels[kind]}</b>
        {doc || signed ? <>
          <span className="text-muted-foreground">{signed ? 'Signed' : doc?.checked_at
            ? `Checked by ${doc.checked_by} · ${new Date(doc.checked_at).toLocaleString()}` : 'Waiting for Office'}</span>
          <Button className="h-11" variant="outline" disabled={open.isPending && openingThisDocument}
            onClick={() => open.mutate(kind)}>Open {labels[kind]}</Button>
          {openingThisDocument && open.data && <Preview file={open.data} />}
          {office && doc && !doc.checked_at && <Button className="h-11" onClick={() => change.mutate({ check: doc.id })}>Mark checked</Button>}
        </> : <>
          <Badge variant="outline">Missing</Badge>
          {kind === 'signature' ? !office && <Signature save={file => change.mutate({ kind, file })} />
            : <Input className="min-h-11 cursor-pointer py-2 file:mr-2 file:cursor-pointer file:rounded file:bg-muted file:px-2" aria-label={labels[kind]} type="file" accept="image/jpeg,image/png"
              onChange={event => {
                const file = event.target.files?.[0]
                if (file) change.mutate({ kind, file })
                event.target.value = ''
              }} />}
        </>}
        {changingThisDocument && change.isPending && <p role="status">Saving {labels[kind]}…</p>}
        {changingThisDocument && change.error && <ErrorMessage>{change.error.message}</ErrorMessage>}
        {openingThisDocument && open.error && <ErrorMessage>{open.error.message}</ErrorMessage>}
      </div>
    })}
  </fieldset></Card></StepTarget>
}

function Preview({ file }: { file: Blob }) {
  return <img className="w-full bg-white" alt="Private upload" ref={node => {
    if (!node) return
    node.src = URL.createObjectURL(file)
    return () => URL.revokeObjectURL(node.src)
  }} />
}
