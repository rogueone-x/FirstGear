import { useMutation } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { BackLink, UnsavedChanges } from '@/app/navigation'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { Label } from '@/shared/ui/label'
import { Outcome, PageHeader, Refusal, useChange } from '@/shared/ui/page'
import { Progress } from '@/shared/ui/progress'
import { RadioGroup, RadioGroupItem } from '@/shared/ui/radio-group'
import { useMe } from '@/shared/useMe'

/** One practice test at a time, kept only on this page until it is submitted. */
export function Practice() {
  const licence = useLicenceDates(useMe().data?.learner?.id)
  const [answers, setAnswers] = useState<(number | undefined)[]>([])
  const [at, setAt] = useState(0)
  const heading = useRef<HTMLHeadingElement>(null)
  const start = useMutation({ mutationFn: () => unwrap(api.GET('/api/practice-test')) })
  const submit = useChange((body: { token: string; answers: number[] }) => unwrap(api.POST('/api/practice-test', { body })))
  const test = start.data
  const questions = test?.questions ?? []
  const question = questions[at]
  const result = submit.data
  const reviewing = test && !question && !result
  useEffect(() => { if (test) heading.current?.focus() }, [at, test])
  const begin = () => { submit.reset(); setAnswers([]); setAt(0); start.mutate() }

  return <div className="grid gap-4">
    <UnsavedChanges when={Boolean(test && !result)}>Your practice answers aren’t saved. You would start again.</UnsavedChanges>
    <PageHeader back={<BackLink to="/learner/progress" label="Progress" />} title="Learner’s Licence practice test"
      context={licence.data?.theory_ready ? 'You are Theory-Ready for the Learner’s Licence test.' : 'Pass three in a row to be Theory-Ready. This isn’t the official test.'} />
    <Refusal error={start.error} />
    {!test && <Button className="justify-self-start" disabled={start.isPending} onClick={begin}>{start.isPending ? 'Loading…' : 'Start practice'}</Button>}
    {test && question && !result && <form className="grid gap-4" onSubmit={(event) => { event.preventDefault(); if (answers[at] !== undefined) setAt(at + 1) }}>
      <Progress aria-label="Questions done" value={at / questions.length * 100} />
      <h2 ref={heading} tabIndex={-1} id="question">Question {at + 1} of {questions.length}. {question.text}</h2>
      <RadioGroup key={at} aria-labelledby="question" value={answers[at] === undefined ? '' : String(answers[at])}
        onValueChange={(value) => setAnswers(questions.map((_, index) => index === at ? Number(value) : answers[index]))}>
        {question.options.map((option, index) => <Label key={index} className="flex min-h-11 items-center gap-3 rounded-lg border p-3 font-normal has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-muted">
          <RadioGroupItem value={String(index)} />{option}
        </Label>)}
      </RadioGroup>
      <div className="flex gap-2">
        {at > 0 && <Button type="button" variant="outline" onClick={() => setAt(at - 1)}>Back</Button>}
        <Button type="submit" disabled={answers[at] === undefined}>{at + 1 === questions.length ? 'Review answers' : 'Next'}</Button>
      </div>
    </form>}
    {reviewing && <div className="grid gap-3">
      <h2 ref={heading} tabIndex={-1}>Review your answers</h2>
      <p>You need {test.pass_mark} of {questions.length} to pass.</p>
      <ol className="divide-y border-y">{questions.map((row, index) => <li key={index} className="flex items-center justify-between gap-3 py-2">
        <span>{index + 1}. {row.text}<b className="block">{row.options[answers[index]!]}</b></span>
        <Button variant="ghost" onClick={() => setAt(index)}>Change<span className="sr-only"> answer {index + 1}</span></Button>
      </li>)}</ol>
      <Refusal error={submit.error} />
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" disabled={submit.isPending} onClick={() => setAt(questions.length - 1)}>Back</Button>
        <Button disabled={submit.isPending} onClick={() => submit.mutate({ token: test.token, answers: answers as number[] })}>{submit.isPending ? 'Submitting…' : 'Submit answers'}</Button>
      </div>
    </div>}
    {test && result && <>
      <Outcome title={`${result.score} of ${questions.length} · ${result.passed ? 'Passed' : 'Not passed yet'}`} tone={result.passed ? 'success' : 'warning'}>
        <p>{result.theory_ready ? 'You are Theory-Ready. Office arranges the official online test.' : 'Three passes in a row make you Theory-Ready.'}</p>
      </Outcome>
      {result.score < questions.length && <section className="grid gap-3"><h2>What to look at again</h2>
        <ul className="divide-y border-y">{questions.map((row, index) => answers[index] !== result.correct[index] && <li key={index} className="py-2">
          <p className="font-medium">{row.text}</p><p>You chose: {row.options[answers[index]!]}</p><p>Correct: <b>{row.options[result.correct[index]]}</b></p>
        </li>)}</ul></section>}
      <Button className="justify-self-start" disabled={start.isPending} onClick={begin}>Practise again</Button>
    </>}
  </div>
}
