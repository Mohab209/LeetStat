import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { Play, Lightbulb, CheckCircle, XCircle, RotateCcw, Sparkles } from 'lucide-react'
import { api } from '../lib/api'
import { useT } from '../lib/i18n'
import { useLanguageStore } from '../store/language'

const DEFAULT_CODE: Record<string, string> = {
  python: '# Write your solution here\nimport numpy as np\n',
  r: '# Write your solution here\n',
}

export function ProblemPage() {
  const { id } = useParams()
  const { t } = useT()
  const { language } = useLanguageStore()

  const [codeLanguage, setCodeLanguage] = useState<'python' | 'r'>('python')
  const [code, setCode] = useState(DEFAULT_CODE.python)
  const [selectedOption, setSelectedOption] = useState<string | null>(null)
  const [fillInAnswer, setFillInAnswer] = useState('')
  const [manualSteps, setManualSteps] = useState('')
  const [showHint, setShowHint] = useState(false)
  const [result, setResult] = useState<any>(null)

  const { data: problem, isLoading } = useQuery({
    queryKey: ['problem', id],
    queryFn: async () => {
      const res = await api.get(`/problems/${id}`)
      return res.data
    }
  })

  // Mode: MCQ if options exist, code if difficulty is hard, otherwise fill-in.
  const mode: 'mcq' | 'fill_in' | 'code' =
    problem?.options ? 'mcq' : problem?.difficulty === 'hard' ? 'code' : 'fill_in'

  const submitMutation = useMutation({
    mutationFn: async () => {
      const payload: any = {
        problem_id: parseInt(id!),
        answer_type: mode,
        manual_steps: manualSteps || undefined,
      }
      if (mode === 'mcq') payload.answer = selectedOption
      if (mode === 'fill_in') payload.answer = fillInAnswer
      if (mode === 'code') {
        payload.code = code
        payload.language = codeLanguage
      }
      const res = await api.post('/submissions/', payload)
      return res.data
    },
    onSuccess: (data) => setResult(data)
  })

  if (isLoading) return <div className="p-8 text-center text-secondary">{t('problem', 'loading')}</div>

  const difficultyColors: Record<string, string> = {
    easy: 'text-dna-emerald border-dna-emerald/20 bg-dna-emerald/5',
    medium: 'text-dna-amber border-dna-amber/20 bg-dna-amber/5',
    hard: 'text-dna-rose border-dna-rose/20 bg-dna-rose/5'
  }

  const title = language === 'en' && problem?.title_en ? problem.title_en : problem?.title
  const description = language === 'en' && problem?.description_en ? problem.description_en : problem?.description
  const question = language === 'en' && problem?.question_en ? problem.question_en : problem?.question
  const hint = language === 'en' && problem?.hint_en ? problem.hint_en : problem?.hint
  const difficultyLabel = (t as any)('difficulty', problem?.difficulty) || problem?.difficulty

  const canSubmit =
    (mode === 'mcq' && !!selectedOption) ||
    (mode === 'fill_in' && fillInAnswer.trim() !== '') ||
    (mode === 'code' && code.trim() !== '')

  return (
    <div className="max-w-7xl mx-auto px-6 py-8">
      <div className="grid lg:grid-cols-2 gap-6">
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          className="space-y-6"
        >
          <div className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default p-6">
            <div className="flex items-center gap-3 mb-4">
              <span className={`px-3 py-1 rounded-full text-xs font-medium border ${difficultyColors[problem?.difficulty || 'easy']}`}>
                {difficultyLabel}
              </span>
              {problem?.is_ai_generated && (
                <span className="px-3 py-1 rounded-full text-xs bg-dna-purple/10 text-dna-purple border border-dna-purple/20">
                  {t('problem', 'aiGenerated')}
                </span>
              )}
            </div>

            <h1 className="text-2xl font-bold mb-4">{title}</h1>
            <div className="prose prose-invert max-w-none">
              <p className="text-primary/80 leading-relaxed whitespace-pre-wrap">
                {description}
              </p>
            </div>

            {problem?.dataset && problem.dataset.headers && problem.dataset.rows && (
              <div className="mt-6 p-4 rounded-xl bg-black/30 border border-border-default overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-secondary border-b border-border-default">
                      {problem.dataset.headers.map((h: string) => (
                        <th key={h} className="text-left p-2">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {problem.dataset.rows.map((row: any[], i: number) => (
                      <tr key={i} className="border-b border-border-default">
                        {row.map((cell, j) => (
                          <td key={j} className="p-2 text-primary/70">{cell}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {problem?.dataset && !(problem.dataset.headers && problem.dataset.rows) && (
              <div className="mt-6 p-4 rounded-xl bg-black/30 border border-border-default overflow-x-auto">
                <pre className="text-sm text-primary/70 whitespace-pre-wrap font-mono">
                  {JSON.stringify(problem.dataset, null, 2)}
                </pre>
              </div>
            )}

            <div className="mt-6 p-4 rounded-xl bg-dna-cyan/5 border border-dna-cyan/20">
              <p className="font-medium text-dna-cyan mb-1">{t('problem', 'question')}</p>
              <p className="text-primary/90">{question}</p>
            </div>
          </div>

          {hint && (
            <motion.button
              whileTap={{ scale: 0.98 }}
              onClick={() => setShowHint(!showHint)}
              className="w-full p-4 rounded-xl bg-dna-amber/5 border border-dna-amber/20 text-left hover:bg-dna-amber/10 transition-colors"
            >
              <div className="flex items-center gap-2 text-dna-amber">
                <Lightbulb className="w-4 h-4" />
                <span className="font-medium">{showHint ? t('problem', 'hideHint') : t('problem', 'needHint')}</span>
              </div>
              {showHint && (
                <motion.p
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  className="mt-3 text-primary/70"
                >
                  {hint}
                </motion.p>
              )}
            </motion.button>
          )}
        </motion.div>

        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          className="space-y-4"
        >
          {/* --- Answer input: MCQ / fill-in / code, depending on the problem --- */}
          {mode === 'mcq' && (
            <div className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default p-6 space-y-2">
              <p className="text-sm text-secondary mb-2">{t('problem', 'chooseAnswer')}</p>
              {problem.options.map((opt: string, i: number) => (
                <button
                  key={i}
                  onClick={() => setSelectedOption(opt)}
                  className={`w-full text-left p-3 rounded-lg border transition-colors ${
                    selectedOption === opt
                      ? 'border-dna-cyan bg-dna-cyan/10 text-primary'
                      : 'border-border-default bg-surface-hover text-primary/80 hover:border-dna-cyan/30'
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          )}

          {mode === 'fill_in' && (
            <div className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default p-6">
              <label className="text-sm text-secondary mb-2 block">{t('problem', 'yourAnswer')}</label>
              <input
                type="text"
                inputMode="decimal"
                value={fillInAnswer}
                onChange={(e) => setFillInAnswer(e.target.value)}
                className="w-full p-3 rounded-lg bg-surface border border-border-default text-primary focus:outline-none focus:border-dna-cyan transition-colors font-mono"
                placeholder="42.5"
              />
            </div>
          )}

          {mode === 'code' && (
            <div className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default overflow-hidden">
              <div className="flex items-center justify-between px-4 py-3 border-b border-border-default">
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-dna-rose" />
                  <div className="w-3 h-3 rounded-full bg-dna-amber" />
                  <div className="w-3 h-3 rounded-full bg-dna-emerald" />
                </div>
                <select
                  value={codeLanguage}
                  onChange={(e) => {
                    const lang = e.target.value as 'python' | 'r'
                    setCodeLanguage(lang)
                    setCode(DEFAULT_CODE[lang])
                  }}
                  className="text-xs bg-transparent text-secondary border border-border-default rounded-md px-2 py-1 focus:outline-none"
                >
                  <option value="python">Python</option>
                  <option value="r">R</option>
                </select>
              </div>

              <textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                className="w-full h-80 bg-[#0d1117] text-primary/90 p-4 font-mono text-sm resize-none focus:outline-none"
                spellCheck={false}
              />
            </div>
          )}

          {/* --- Manual solution steps (optional, AI-graded) --- */}
          <div className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default p-4">
            <label className="text-sm text-secondary mb-2 block">{t('problem', 'writeSteps')}</label>
            <textarea
              value={manualSteps}
              onChange={(e) => setManualSteps(e.target.value)}
              placeholder={t('problem', 'stepsPlaceholder')}
              className="w-full h-28 bg-surface-hover rounded-lg p-3 text-sm text-primary/90 resize-none focus:outline-none border border-border-default focus:border-dna-cyan transition-colors"
            />
          </div>

          <div className="flex gap-3">
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => submitMutation.mutate()}
              disabled={submitMutation.isPending || !canSubmit}
              className="flex-1 py-3 rounded-xl bg-gradient-to-r from-dna-cyan to-dna-purple text-primary font-medium flex items-center justify-center gap-2 hover:opacity-90 transition-opacity disabled:opacity-50"
            >
              <Play className="w-4 h-4" />
              {submitMutation.isPending ? t('problem', 'running') : t('problem', 'submitSolution')}
            </motion.button>

            {mode === 'code' && (
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setCode(DEFAULT_CODE[codeLanguage])}
                className="px-4 py-3 rounded-xl bg-surface-hover text-secondary hover:text-primary transition-colors"
              >
                <RotateCcw className="w-4 h-4" />
              </motion.button>
            )}
          </div>

          {result && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`p-4 rounded-xl border ${
                result.is_correct
                  ? 'bg-dna-emerald/5 border-dna-emerald/20'
                  : 'bg-dna-rose/5 border-dna-rose/20'
              }`}
            >
              <div className="flex items-center gap-2 mb-2">
                {result.is_correct ? (
                  <CheckCircle className="w-5 h-5 text-dna-emerald" />
                ) : (
                  <XCircle className="w-5 h-5 text-dna-rose" />
                )}
                <span className={`font-medium ${result.is_correct ? 'text-dna-emerald' : 'text-dna-rose'}`}>
                  {result.is_correct ? t('problem', 'correct') : t('problem', 'notQuite')}
                </span>
                <span className="text-secondary ml-auto">{t('problem', 'score')} {result.score}</span>
              </div>
              {result.output && (
                <pre className="text-sm text-primary/70 bg-black/20 p-3 rounded-lg overflow-x-auto">
                  {result.output}
                </pre>
              )}
              {result.error && (
                <pre className="text-sm text-dna-rose bg-black/20 p-3 rounded-lg overflow-x-auto mt-2">
                  {result.error}
                </pre>
              )}
            </motion.div>
          )}

          {result?.ai_step_feedback && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="p-4 rounded-xl border border-dna-purple/20 bg-dna-purple/5"
            >
              <div className="flex items-center gap-2 mb-2 text-dna-purple">
                <Sparkles className="w-4 h-4" />
                <span className="font-medium">{t('problem', 'aiStepFeedback')}</span>
                {result.ai_step_score !== null && result.ai_step_score !== undefined && (
                  <span className="text-secondary ml-auto text-sm">
                    {t('problem', 'stepScore')} {result.ai_step_score}
                  </span>
                )}
              </div>
              <p className="text-primary/80 text-sm leading-relaxed">{result.ai_step_feedback}</p>
            </motion.div>
          )}
        </motion.div>
      </div>
    </div>
  )
}
