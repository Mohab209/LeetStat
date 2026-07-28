import { motion } from 'framer-motion'
import { useQuery } from '@tanstack/react-query'
import { Zap, Target, TrendingUp, Award, Flame } from 'lucide-react'
import { api } from '../lib/api'
import { useT } from '../lib/i18n'

export function DNAPage() {
  const { t } = useT()
  const { data: dna, isLoading } = useQuery({
    queryKey: ['dna'],
    queryFn: async () => {
      const res = await api.get('/dna/')
      return res.data
    }
  })

  if (isLoading) return <DNASkeleton />

  const topicColors: Record<string, string> = {
    descriptive_stats: '#06b6d4',
    probability: '#8b5cf6',
    distributions: '#f59e0b',
    hypothesis_testing: '#f43f5e',
    regression: '#10b981',
    anova: '#ec4899',
    experimental_design: '#6366f1',
    bayesian: '#14b8a6',
    time_series: '#f97316'
  }

  const topicNames: Record<string, string> = {
    descriptive_stats: t('topics', 'descriptive_stats'),
    probability: t('topics', 'probability'),
    distributions: t('topics', 'distributions'),
    hypothesis_testing: t('topics', 'hypothesis_testing'),
    regression: t('topics', 'regression'),
    anova: t('topics', 'anova'),
    experimental_design: t('topics', 'experimental_design'),
    bayesian: t('topics', 'bayesian'),
    time_series: t('topics', 'time_series')
  }

  return (
    <div className="max-w-7xl mx-auto px-6 py-8">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <h1 className="text-4xl font-bold mb-2 bg-gradient-to-r from-dna-cyan to-dna-purple bg-clip-text text-transparent">
          {t('dna', 'title')}
        </h1>
        <p className="text-secondary">{t('dna', 'subtitle')}</p>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <StatCard icon={Zap} label={t('dna', 'overall')} value={`${dna?.overall_proficiency}%`} color="text-dna-cyan" bg="bg-dna-cyan/10" />
        <StatCard icon={Target} label={t('dna', 'accuracy')} value={`${dna?.accuracy}%`} color="text-dna-purple" bg="bg-dna-purple/10" />
        <StatCard icon={Flame} label={t('dna', 'streak')} value={`${dna?.current_streak} ${t('dna', 'days')}`} color="text-dna-amber" bg="bg-dna-amber/10" />
        <StatCard icon={Award} label={t('dna', 'rank')} value={dna?.rank} color="text-dna-emerald" bg="bg-dna-emerald/10" />
      </div>

      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ delay: 0.2 }}
        className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default p-8 mb-8"
      >
        <h2 className="text-xl font-semibold mb-6 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-dna-cyan" />
          {t('dna', 'helixTitle')}
        </h2>

        <div className="relative h-80 flex items-center justify-center">
          <svg viewBox="0 0 400 400" className="w-full h-full max-w-md">
            <defs>
              {Object.entries(topicColors).map(([topic, color]) => (
                <linearGradient key={topic} id={`grad-${topic}`} x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor={color} stopOpacity="0.3" />
                  <stop offset="100%" stopColor={color} stopOpacity="1" />
                </linearGradient>
              ))}
            </defs>

            {Object.entries(dna?.topic_scores || {}).map(([topic, score], i) => {
              const angle = (i / 9) * Math.PI * 2 - Math.PI / 2
              const radius = 80 + (score as number) * 0.8
              const x = 200 + Math.cos(angle) * radius
              const y = 200 + Math.sin(angle) * radius

              return (
                <g key={topic}>
                  <line
                    x1={200}
                    y1={200}
                    x2={x}
                    y2={y}
                    stroke={topicColors[topic] || '#64748b'}
                    strokeWidth="2"
                    strokeOpacity="0.5"
                  />
                  <circle
                    cx={x}
                    cy={y}
                    r={6 + (score as number) * 0.05}
                    fill={topicColors[topic] || '#64748b'}
                    className="animate-pulse-glow"
                  />
                  <text
                    x={200 + Math.cos(angle) * (radius + 25)}
                    y={200 + Math.sin(angle) * (radius + 25)}
                    fill="white"
                    fontSize="11"
                    textAnchor="middle"
                    dominantBaseline="middle"
                  >
                    {topicNames[topic] || topic}
                  </text>
                  <text
                    x={x}
                    y={y + 4}
                    fill="white"
                    fontSize="10"
                    textAnchor="middle"
                    fontWeight="bold"
                  >
                    {score as number}
                  </text>
                </g>
              )
            })}

            <circle cx="200" cy="200" r="60" fill="none" stroke="white" strokeOpacity="0.1" strokeWidth="1" />
            <text x="200" y="200" fill="white" fontSize="14" textAnchor="middle" dominantBaseline="middle" fontWeight="bold">
              {dna?.overall_proficiency}%
            </text>
          </svg>
        </div>
      </motion.div>

      <div className="grid md:grid-cols-2 gap-6">
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.4 }}
          className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default p-6"
        >
          <h3 className="text-lg font-semibold mb-4">{t('dna', 'recommendations')}</h3>
          <div className="space-y-3">
            {dna?.recommendations?.map((rec: any, i: number) => (
              <div
                key={i}
                className={`p-4 rounded-xl border ${
                  rec.priority === 'high' ? 'border-dna-rose/30 bg-dna-rose/5' :
                  rec.priority === 'medium' ? 'border-dna-amber/30 bg-dna-amber/5' :
                  'border-dna-cyan/30 bg-dna-cyan/5'
                }`}
              >
                <p className="text-sm text-primary/90">{rec.message}</p>
                {rec.action && (
                  <button className="mt-2 text-xs font-medium text-dna-cyan hover:text-dna-purple transition-colors">
                    {rec.action} →
                  </button>
                )}
              </div>
            ))}
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.5 }}
          className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default p-6"
        >
          <h3 className="text-lg font-semibold mb-4">{t('dna', 'nextMilestones')}</h3>
          <div className="space-y-4">
            {dna?.next_milestones?.map((m: any, i: number) => (
              <div key={i}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-primary/70">{m.label}</span>
                  <span className="text-dna-cyan">{m.current}/{m.target}</span>
                </div>
                <div className="h-2 bg-surface-hover rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${m.progress}%` }}
                    transition={{ delay: 0.6 + i * 0.1, duration: 0.8 }}
                    className="h-full rounded-full bg-gradient-to-r from-dna-cyan to-dna-purple"
                  />
                </div>
              </div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  )
}

function StatCard({ icon: Icon, label, value, color, bg }: any) {
  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      className="bg-surface/50 backdrop-blur-sm rounded-2xl border border-border-default p-4"
    >
      <div className={`w-10 h-10 rounded-xl ${bg} flex items-center justify-center mb-3`}>
        <Icon className={`w-5 h-5 ${color}`} />
      </div>
      <p className="text-2xl font-bold text-primary mb-1">{value}</p>
      <p className="text-sm text-secondary">{label}</p>
    </motion.div>
  )
}

function DNASkeleton() {
  return (
    <div className="max-w-7xl mx-auto px-6 py-8 animate-pulse">
      <div className="h-10 w-48 bg-surface-hover rounded-lg mb-4" />
      <div className="h-4 w-96 bg-surface-hover rounded mb-8" />
      <div className="grid grid-cols-4 gap-4 mb-8">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="h-32 bg-surface-hover rounded-2xl" />
        ))}
      </div>
    </div>
  )
}
