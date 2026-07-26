import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Dna, Mail, Lock, User as UserIcon } from 'lucide-react'
import { api } from '../lib/api'
import { useAuthStore } from '../store/auth'

export function AuthPage() {
  const [isLogin, setIsLogin] = useState(true)
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()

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
        const { access_token, refresh_token } = res.data
        const me = await api.get('/auth/me', {
          headers: { Authorization: `Bearer ${access_token}` }
        })
        setAuth(me.data, access_token)
        navigate('/')
      } else {
        await api.post('/auth/register', { email, username, password })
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
            <Dna className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-2xl font-bold">{isLogin ? 'Welcome Back' : 'Join LeetStat'}</h1>
          <p className="text-dna-slate mt-1">{isLogin ? 'Continue your statistical journey' : 'Start building your StatDNA'}</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {!isLogin && (
            <div className="relative">
              <UserIcon className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-dna-slate" />
              <input
                type="text"
                placeholder="Username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full pl-12 pr-4 py-3 rounded-xl bg-dna-surface border border-white/10 text-white placeholder-dna-slate focus:outline-none focus:border-dna-cyan transition-colors"
                required
              />
            </div>
          )}

          <div className="relative">
            <Mail className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-dna-slate" />
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full pl-12 pr-4 py-3 rounded-xl bg-dna-surface border border-white/10 text-white placeholder-dna-slate focus:outline-none focus:border-dna-cyan transition-colors"
              required
            />
          </div>

          <div className="relative">
            <Lock className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-dna-slate" />
            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full pl-12 pr-4 py-3 rounded-xl bg-dna-surface border border-white/10 text-white placeholder-dna-slate focus:outline-none focus:border-dna-cyan transition-colors"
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
            className="w-full py-3 rounded-xl bg-gradient-to-r from-dna-cyan to-dna-purple text-white font-medium hover:opacity-90 transition-opacity disabled:opacity-50"
          >
            {loading ? 'Loading...' : isLogin ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <p className="text-center mt-6 text-dna-slate text-sm">
          {isLogin ? "Don't have an account? " : "Already have an account? "}
          <button
            onClick={() => setIsLogin(!isLogin)}
            className="text-dna-cyan hover:text-dna-purple transition-colors"
          >
            {isLogin ? 'Sign Up' : 'Sign In'}
          </button>
        </p>
      </motion.div>
    </div>
  )
}
