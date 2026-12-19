import { Progress as ProgressBar } from '@/shared/ui/progress'
import { Card } from '@/shared/ui/card'
import { ErrorMessage } from '@/shared/ui/feedback'
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

export function Practice() {
  const [answers, setAnswers] = useState<number[]>([])
  const start = useMutation({ mutationFn: () => unwrap(api.GET('/api/practice-test')) })
  const submit = useMutation({
    mutationFn: (token: string) => unwrap(api.POST('/api/practice-test', { body: { token, answers } })),
  })
  const test = start.data
  const question = test?.questions[answers.length]
  const result = submit.data
  return <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
    <h2 className="font-semibold">Learner’s Licence practice test</h2>
    {(start.error || submit.error) && <ErrorMessage>{start.error?.message ?? submit.error?.message}</ErrorMessage>}
    {question && <ProgressBar aria-label="Questions answered" value={answers.length * 10} />}
    {question && <fieldset className="grid gap-2" key={answers.length}>
      <legend className="mb-3">{answers.length + 1} of 10 · {question.text}</legend>
      {question.options.map((option, i) => <Button className="h-auto min-h-11 justify-start whitespace-normal text-left"
        variant="outline" key={i} onClick={() => setAnswers([...answers, i])}>{option}</Button>)}
    </fieldset>}
    {test && !result && <p>Pass mark: {test.pass_mark}/10. Pass three in a row for Theory-Ready.</p>}
    {test && !question && !result && <Button disabled={submit.isPending}
      onClick={() => submit.mutate(test.token)}>Submit answers</Button>}
    {result && test && <>
      <p role="status">{result.score}/10 · {result.passed ? 'Passed' : 'Try again'}
        {result.theory_ready && ' · Theory-Ready for the online test'}</p>
      {test.questions.map((q, i) => answers[i] !== result.correct[i] && <div key={i}>
        <p className="font-medium">{q.text}</p>
        <p>You chose: {q.options[answers[i]]}</p><p>Correct: {q.options[result.correct[i]]}</p>
      </div>)}
    </>}
    {(!test || result || submit.error) && <Button disabled={start.isPending} onClick={() => {
      submit.reset()
      setAnswers([])
      start.mutate()
    }}>{start.isPending ? 'Loading…' : 'Start practice test'}</Button>}
  </section></Card>
}
