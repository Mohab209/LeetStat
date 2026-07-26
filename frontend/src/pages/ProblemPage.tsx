import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { Play, Lightbulb, CheckCircle, XCircle, RotateCcw } from 'lucide-react'
import { api } from '../lib/api'

export function ProblemPage() {
  const { id } = useParams()
  const [code, setCode] = useState('# Write your solution here\nimport numpy as np\n')
  const [showHint, setShowHint] = useState(false)
  const [result, setResult] = useState<any>(null)

  const { data: problem, isLoading } = useQuery({
    queryKey: ['problem', id],
    queryFn: async () => {
      const res = await api.get(`/problems/${id}`)
      return res.data
    }
  })

  const submitMutation = useMutation({
    mutationFn: async () => {
      const res = await api.post('/submissions/', {
        problem_id: parseInt(id!),
        code,
        language: 'python'
      })
      return res.data
    },
    onSuccess: (data) => setResult(data)
  })

  if (isLoading) return <div className="p-8 text-center text-dna-slate">Loading...</div>

  const difficultyColors: Record<string, string> = {
    easy: 'text-dna-emerald border-dna-emerald/20 bg-dna-emerald/5',
    medium: 'text-dna-amber border-dna-amber/20 bg-dna-amber/5',
    hard: 'text-dna-rose border-dna-rose/20 bg-dna-rose/5'
  }

  return (
    <div className="max-w-7xl mx-auto px-6 py-8">
      <div className="grid lg:grid-cols-2 gap-6">
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          className="space-y-6"
        >
          <div className="bg-dna-surface/50 backdrop-blur-sm rounded-2xl border border-white/5 p-6">
            <div className="flex items-center gap-3 mb-4">
              <span className={`px-3 py-1 rounded-full text-xs font-medium border ${difficultyColors[problem?.difficulty || 'easy']}`}>
                {problem?.difficulty}
              </span>
              {problem?.is_ai_generated && (
                <span className="px-3 py-1 rounded-full text-xs bg-dna-purple/10 text-dna-purple border border-dna-purple/20">
                  AI Generated
                </span>
              )}
            </div>

            <h1 className="text-2xl font-bold mb-4">{problem?.title}</h1>
            <div className="prose prose-invert max-w-none">
              <p className="text-white/80 leading-relaxed whitespace-pre-wrap">
                {problem?.description}
              </p>
            </div>

            {problem?.dataset && (
              <div className="mt-6 p-4 rounded-xl bg-black/30 border border-white/5 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-dna-slate border-b border-white/10">
                      {problem.dataset.headers.map((h: string) => (
                        <th key={h} className="text-left p-2">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {problem.dataset.rows.map((row: any[], i: number) => (
                      <tr key={i} className="border-b border-white/5">
                        {row.map((cell, j) => (
                          <td key={j} className="p-2 text-white/70">{cell}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="mt-6 p-4 rounded-xl bg-dna-cyan/5 border border-dna-cyan/20">
              <p className="font-medium text-dna-cyan mb-1">Question:</p>
              <p className="text-white/90">{problem?.question}</p>
            </div>

            {problem?.options && (
              <div className="mt-4 space-y-2">
                {problem.options.map((opt: string, i: number) => (
                  <div key={i} className="p-3 rounded-lg bg-white/5 border border-white/5 hover:border-dna-cyan/30 transition-colors cursor-pointer">
                    {opt}
                  </div>
                ))}
              </div>
            )}
          </div>

          {problem?.hint && (
            <motion.button
              whileTap={{ scale: 0.98 }}
              onClick={() => setShowHint(!showHint)}
              className="w-full p-4 rounded-xl bg-dna-amber/5 border border-dna-amber/20 text-left hover:bg-dna-amber/10 transition-colors"
            >
              <div className="flex items-center gap-2 text-dna-amber">
                <Lightbulb className="w-4 h-4" />
                <span className="font-medium">{showHint ? 'Hide Hint' : 'Need a Hint?'}</span>
              </div>
              {showHint && (
                <motion.p
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  className="mt-3 text-white/70"
                >
                  {problem.hint}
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
          <div className="bg-dna-surface/50 backdrop-blur-sm rounded-2xl border border-white/5 overflow-hidden">
            <div className="flex items-center justify-between px-4 py-3 border-b border-white/5">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-dna-rose" />
                <div className="w-3 h-3 rounded-full bg-dna-amber" />
                <div className="w-3 h-3 rounded-full bg-dna-emerald" />
              </div>
              <span className="text-xs text-dna-slate">main.py</span>
            </div>

            <textarea
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className="w-full h-96 bg-[#0d1117] text-white/90 p-4 font-mono text-sm resize-none focus:outline-none"
              spellCheck={false}
            />
          </div>

          <div className="flex gap-3">
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => submitMutation.mutate()}
              disabled={submitMutation.isPending}
              className="flex-1 py-3 rounded-xl bg-gradient-to-r from-dna-cyan to-dna-purple text-white font-medium flex items-center justify-center gap-2 hover:opacity-90 transition-opacity disabled:opacity-50"
            >
              <Play className="w-4 h-4" />
              {submitMutation.isPending ? 'Running...' : 'Submit Solution'}
            </motion.button>

            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => setCode('# Write your solution here\nimport numpy as np\n')}
              className="px-4 py-3 rounded-xl bg-white/5 text-dna-slate hover:text-white transition-colors"
            >
              <RotateCcw className="w-4 h-4" />
            </motion.button>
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
                  {result.is_correct ? 'Correct!' : 'Not quite right'}
                </span>
                <span className="text-dna-slate ml-auto">Score: {result.score}</span>
              </div>
              {result.output && (
                <pre className="text-sm text-white/70 bg-black/20 p-3 rounded-lg overflow-x-auto">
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
        </motion.div>
      </div>
    </div>
  )
}
