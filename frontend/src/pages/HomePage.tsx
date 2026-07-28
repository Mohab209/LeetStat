import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useQuery } from '@tanstack/react-query'
import { Sparkles, ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { useT } from '../lib/i18n'

export function HomePage() {
  const [activeTab, setActiveTab] = useState<'recommended' | 'all'>('recommended')
  const { t } = useT()

  const { data: recommended } = useQuery({
    queryKey: ['recommended'],
    queryFn: async () => {
      const res = await api.get('/problems/recommended?count=6')
      return res.data
    }
  })

  const { data: allProblems } = useQuery({
    queryKey: ['problems'],
    queryFn: async () => {
      const res = await api.get('/problems/?limit=12')
      return res.data
    }
  })

  const problems = activeTab === 'recommended' ? recommended : allProblems

  return (
    <div className="max-w-7xl mx-auto px-6 py-8">
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center mb-12"
      >
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-dna-cyan/10 border border-dna-cyan/20 text-dna-cyan text-sm mb-6">
          <Sparkles className="w-4 h-4" />
          {t('home', 'badge')}
        </div>
        <h1 className="text-5xl md:text-6xl font-bold mb-4">
          {t('home', 'titleStart')}{' '}
          <span className="bg-gradient-to-r from-dna-cyan via-dna-purple to-dna-amber bg-clip-text text-transparent">
            {t('home', 'titleHighlight')}
          </span>
        </h1>
        <p className="text-secondary text-lg max-w-2xl mx-auto">
          {t('home', 'subtitle')}
        </p>
      </motion.div>

      <div className="flex justify-center gap-2 mb-8">
        {(['recommended', 'all'] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-6 py-3 rounded-xl text-sm font-medium transition-all ${
              activeTab === tab
                ? 'bg-surface-hover-strong text-primary shadow-lg shadow-dna-cyan/10'
                : 'text-secondary hover:text-primary hover:bg-surface-hover'
            }`}
          >
            {tab === 'recommended' ? t('home', 'forYou') : t('home', 'problemBank')}
          </button>
        ))}
      </div>

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
        <AnimatePresence mode="popLayout">
          {problems?.map((problem: any, i: number) => (
            <ProblemCard key={problem.id} problem={problem} index={i} />
          ))}
        </AnimatePresence>
      </div>
    </div>
  )
}

function ProblemCard({ problem, index }: { problem: any; index: number }) {
  const { t, language } = useT()

  const difficultyColors: Record<string, string> = {
    easy: 'text-dna-emerald border-dna-emerald/20 bg-dna-emerald/5',
    medium: 'text-dna-amber border-dna-amber/20 bg-dna-amber/5',
    hard: 'text-dna-rose border-dna-rose/20 bg-dna-rose/5'
  }

  const topicIcons: Record<string, string> = {
    descriptive_stats: '📊',
    probability: '🎲',
    distributions: '📈',
    hypothesis_testing: '🔬',
    regression: '📉',
    anova: '📋',
    experimental_design: '🧪',
    bayesian: '🎯',
    time_series: '⏱️'
  }

  const title = language === 'en' && problem.title_en ? problem.title_en : problem.title
  const topicLabel = (t as any)('topics', problem.topic) || problem.topic
  const difficultyLabel = (t as any)('difficulty', problem.difficulty) || problem.difficulty

  return (
    <motion.div
      layout
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      transition={{ delay: index * 0.05 }}
      whileHover={{ y: -4, transition: { duration: 0.2 } }}
    >
      <Link
        to={`/problem/${problem.id}`}
        className="block p-6 rounded-2xl bg-surface/50 backdrop-blur-sm border border-border-default hover:border-dna-cyan/30 transition-all group"
      >
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            <span className="text-2xl">{topicIcons[problem.topic] || '📐'}</span>
            <div>
              <h3 className="font-semibold text-primary group-hover:text-dna-cyan transition-colors line-clamp-1">
                {title}
              </h3>
              <p className="text-xs text-secondary">{topicLabel}</p>
            </div>
          </div>
          {problem.is_ai_generated && (
            <Sparkles className="w-4 h-4 text-dna-purple" />
          )}
        </div>

        <div className="flex items-center gap-2 mb-4">
          <span className={`px-3 py-1 rounded-full text-xs font-medium border ${difficultyColors[problem.difficulty]}`}>
            {difficultyLabel}
          </span>
          <span className="text-xs text-secondary">
            {problem.solve_count} {t('home', 'solves')}
          </span>
        </div>

        <div className="flex items-center justify-between">
          <div className="flex -space-x-2">
            {[...Array(Math.min(3, Math.floor(problem.solve_count / 10) + 1))].map((_, i) => (
              <div
                key={i}
                className="w-6 h-6 rounded-full bg-gradient-to-br from-dna-cyan to-dna-purple border-2 border-base"
              />
            ))}
          </div>
          <div className="w-8 h-8 rounded-lg bg-surface-hover flex items-center justify-center group-hover:bg-dna-cyan/20 transition-colors">
            <ChevronRight className="w-4 h-4 text-secondary group-hover:text-dna-cyan" />
          </div>
        </div>
      </Link>
    </motion.div>
  )
}
