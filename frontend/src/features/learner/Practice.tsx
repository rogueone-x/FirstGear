import { useMutation } from '@tanstack/react-query'
import { cn } from 'cn'
import { useEffect, useRef, useState } from 'react'
import { BackLink, UnsavedChanges } from '@/app/navigation'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { Outcome, PageHeader, Refusal, Tag, useChange } from '@/shared/ui/page'
import { Progress } from '@/shared/ui/progress'
import { useMe } from '@/shared/useMe'

type Answer = { selected: number; correct: number }

/** One practice test at a time, kept only on this page until it is submitted. */
export function Practice() {
  const licence = useLicenceDates(useMe().data?.learner?.id)
  const [answers, setAnswers] = useState<Answer[]>([])
  const [at, setAt] = useState(0)
  const heading = useRef<HTMLHeadingElement>(null)
  const start = useMutation({ mutationFn: () => unwrap(api.GET('/api/practice-test')) })
  const check = useMutation({
    mutationFn: (body: { token: string; question_index: number; option_index: number }) =>
      unwrap(api.POST('/api/practice-test/answer', { body })),
    onSuccess: (feedback, request) => {
      setAnswers((previous) => previous.length === request.question_index
        ? [...previous, { selected: request.option_index, correct: feedback.correct_option }]
        : previous)
    },
  })
  const submit = useChange((body: { token: string; answers: number[] }) => unwrap(api.POST('/api/practice-test', { body })))
  const test = start.data
  const questions = test?.questions ?? []
  const question = questions[at]
  const answer = answers[at]
  const locked = check.isPending || answer !== undefined
  const lastQuestion = at + 1 === questions.length
  const allAnswered = answers.length === questions.length
  const result = submit.data
  const reviewing = test && !question && !result
  useEffect(() => { if (test) heading.current?.focus() }, [at, test])
  const begin = () => { check.reset(); submit.reset(); setAnswers([]); setAt(0); start.mutate() }
  const goToQuestion = (index: number) => { check.reset(); setAt(index) }

  return <div className="grid gap-4">
    <UnsavedChanges when={Boolean(test && !result)}>Your practice answers aren’t saved. You would start again.</UnsavedChanges>
    <PageHeader back={<BackLink to="/learner/progress" label="Progress" />} title="Learner’s Licence practice test"
      context={licence.data?.theory_ready ? 'You are Theory-Ready for the Learner’s Licence test.' : 'Pass three in a row to be Theory-Ready. This isn’t the official test.'} />
    <Refusal error={start.error} />
    {!test && <Button className="justify-self-start" disabled={start.isPending} onClick={begin}>{start.isPending ? 'Loading…' : 'Start practice'}</Button>}
    {test && question && !result && <div className="grid gap-4">
      <Progress aria-label="Questions answered" value={answers.length / questions.length * 100} />
      <h2 ref={heading} tabIndex={-1} id="question">Question {at + 1} of {questions.length}. {question.text}</h2>
      {at === 0 && !answer && <p className="text-muted-foreground">Your first choice counts. You’ll see the correct answer before moving on.</p>}
      <div key={at} role="group" aria-labelledby="question" className="grid gap-2">
        {question.options.map((option, index) => {
          const correct = index === answer?.correct
          const incorrect = index === answer?.selected && !correct
          return <Button key={index} type="button" variant="outline" aria-disabled={locked}
            tabIndex={locked && index !== (answer?.selected ?? check.variables?.option_index) ? -1 : undefined}
            className={cn(
              'h-auto min-h-11 justify-start whitespace-normal rounded-lg p-3 text-left font-normal aria-disabled:pointer-events-none',
              correct && 'border-success/30 bg-success-surface text-success dark:border-success/30 dark:bg-success-surface',
              incorrect && 'border-urgent/30 bg-urgent-surface text-urgent dark:border-urgent/30 dark:bg-urgent-surface',
            )}
            onClick={() => {
              if (!locked) check.mutate({ token: test.token, question_index: at, option_index: index })
            }}>
            <span className="min-w-0 flex-1">{option}</span>
            {correct && <span className="text-xs font-medium">Correct</span>}
            {incorrect && <span className="text-xs font-medium">Incorrect</span>}
          </Button>
        })}
        <p role="status" className="sr-only">
          {check.isPending && 'Checking answer…'}
          {answer && (answer.selected === answer.correct
            ? 'Correct!'
            : `Incorrect. Correct answer: ${question.options[answer.correct]}`)}
        </p>
      </div>
      <Refusal error={check.error} />
      <div className="flex flex-wrap gap-2">
        {at > 0 && <Button type="button" variant="outline" disabled={check.isPending} onClick={() => goToQuestion(at - 1)}>Back</Button>}
        <Button type="button" disabled={!answer || check.isPending} onClick={() => goToQuestion(at + 1)}>
          {check.isPending ? 'Checking…' : lastQuestion ? 'Review answers' : 'Next'}
        </Button>
        {allAnswered && !lastQuestion && <Button type="button" variant="outline" onClick={() => goToQuestion(questions.length)}>Review answers</Button>}
      </div>
    </div>}
    {reviewing && <div className="grid gap-3">
      <h2 ref={heading} tabIndex={-1}>Review your answers</h2>
      <p>You need {test.pass_mark} of {questions.length} to pass.</p>
      <ol className="divide-y border-y">{questions.map((row, index) => <li key={index} className="flex items-center justify-between gap-3 py-2">
        <span>{index + 1}. {row.text}<b className="block">{row.options[answers[index].selected]}</b></span>
        <Button variant="ghost" disabled={submit.isPending} onClick={() => goToQuestion(index)}>View<span className="sr-only"> question {index + 1}</span></Button>
      </li>)}</ol>
      <Refusal error={submit.error} />
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" disabled={submit.isPending} onClick={() => goToQuestion(questions.length - 1)}>Back</Button>
        <Button disabled={submit.isPending} onClick={() => submit.mutate({ token: test.token, answers: answers.map(({ selected }) => selected) })}>{submit.isPending ? 'Submitting…' : 'Submit answers'}</Button>
      </div>
    </div>}
    {test && result && <>
      <Outcome title={`${result.score} of ${questions.length} · ${result.passed ? 'Passed' : 'Not passed yet'}`} tone={result.passed ? 'success' : 'warning'}>
        <p>{result.theory_ready ? 'You are Theory-Ready. Office arranges the official online test.' : 'Three passes in a row make you Theory-Ready.'}</p>
      </Outcome>
      <section className="grid gap-3">
        <h2>Answer review</h2>
        <ol className="divide-y border-y">{questions.map((row, index) => {
          const selected = answers[index].selected
          const correct = result.correct[index]
          return <li key={index} className="grid gap-1 py-2">
            <p className="font-medium">{index + 1}. {row.text}</p>
            <Tag tone={selected === correct ? 'success' : 'urgent'}>{selected === correct ? 'Correct' : 'Incorrect'}</Tag>
            {selected !== correct && <p className="text-urgent">You chose: {row.options[selected]}</p>}
            <p className="text-success">Correct answer: <b>{row.options[correct]}</b></p>
          </li>
        })}</ol>
      </section>
      <Button className="justify-self-start" disabled={start.isPending} onClick={begin}>Practise again</Button>
    </>}
  </div>
}
