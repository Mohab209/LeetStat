import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Dna, Mail, Lock, User as UserIcon } from 'lucide-react'
import { api } from '../lib/api'
import { useAuthStore } from '../store/auth'
import { useT } from '../lib/i18n'
import { useLanguageStore } from '../store/language'

export function AuthPage() {
  const [isLogin, setIsLogin] = useState(true)
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()
  const { t } = useT()
  const { language } = useLanguageStore()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      if (isLogin) {
        const res = await api.post('/auth/login', new URLSearchParams({
          username: email,
          password
        }), {
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
        })
        const { access_token } = res.data
        const me = await api.get('/auth/me', {
          headers: { Authorization: `Bearer ${access_token}` }
        })
        setAuth(me.data, access_token)
        navigate('/')
      } else {
        await api.post('/auth/register', { email, username, password, preferred_lang: language })
        const res = await api.post('/auth/login', new URLSearchParams({
          username: email,
          password
        }), {
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
        })
        const { access_token } = res.data
        const me = await api.get('/auth/me', {
          headers: { Authorization: `Bearer ${access_token}` }
        })
        setAuth(me.data, access_token)
        navigate('/')
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-[calc(100vh-4rem)] flex items-center justify-center px-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-dna-cyan to-dna-purple flex items-center justify-center mx-auto mb-4">
            <Dna className="w-8 h-8 text-primary" />
          </div>
          <h1 className="text-2xl font-bold">{isLogin ? t('auth', 'welcomeBack') : t('auth', 'joinLeetStat')}</h1>
          <p className="text-secondary mt-1">{isLogin ? t('auth', 'continueJourney') : t('auth', 'startBuilding')}</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {!isLogin && (
            <div className="relative">
              <UserIcon className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary" />
              <input
                type="text"
                placeholder={t('auth', 'username')}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
                className="w-full pl-12 pr-4 py-3 rounded-xl bg-surface border border-border-default text-primary placeholder-secondary focus:outline-none focus:border-dna-cyan transition-colors"
                required
              />
            </div>
          )}

          <div className="relative">
            <Mail className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary" />
            <input
              type="email"
              placeholder={t('auth', 'email')}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              className="w-full pl-12 pr-4 py-3 rounded-xl bg-surface border border-border-default text-primary placeholder-secondary focus:outline-none focus:border-dna-cyan transition-colors"
              required
            />
          </div>

          <div className="relative">
            <Lock className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary" />
            <input
              type="password"
              placeholder={t('auth', 'password')}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={isLogin ? 'current-password' : 'new-password'}
              className="w-full pl-12 pr-4 py-3 rounded-xl bg-surface border border-border-default text-primary placeholder-secondary focus:outline-none focus:border-dna-cyan transition-colors"
              required
            />
          </div>

          {error && (
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-dna-rose text-sm text-center"
            >
              {error}
            </motion.p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 rounded-xl bg-gradient-to-r from-dna-cyan to-dna-purple text-primary font-medium hover:opacity-90 transition-opacity disabled:opacity-50"
          >
            {loading ? t('auth', 'loading') : isLogin ? t('auth', 'signIn') : t('auth', 'createAccount')}
          </button>
        </form>

        <p className="text-center mt-6 text-secondary text-sm">
          {isLogin ? t('auth', 'noAccount') : t('auth', 'haveAccount')}
          <button
            onClick={() => setIsLogin(!isLogin)}
            className="text-dna-cyan hover:text-dna-purple transition-colors"
          >
            {isLogin ? t('auth', 'signUp') : t('auth', 'signIn')}
          </button>
        </p>
      </motion.div>
    </div>
  )
}
