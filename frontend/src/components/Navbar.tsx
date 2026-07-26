import { Link, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Dna, Trophy, LogOut } from 'lucide-react'
import { useAuthStore } from '../store/auth'

export function Navbar() {
  const location = useLocation()
  const { user, logout } = useAuthStore()

  const navItems = [
    { path: '/', label: 'Practice', icon: Dna },
    { path: '/dna', label: 'StatDNA', icon: Trophy },
  ]

  return (
    <nav className="sticky top-0 z-50 backdrop-blur-xl bg-dna-base/80 border-b border-white/5">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-3 group">
          <div className="relative">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-dna-cyan to-dna-purple flex items-center justify-center">
              <Dna className="w-5 h-5 text-white" />
            </div>
            <div className="absolute inset-0 rounded-xl bg-gradient-to-br from-dna-cyan to-dna-purple blur-lg opacity-50 group-hover:opacity-75 transition-opacity" />
          </div>
          <span className="text-xl font-bold bg-gradient-to-r from-dna-cyan via-dna-purple to-dna-amber bg-clip-text text-transparent">
            LeetStat
          </span>
        </Link>

        <div className="flex items-center gap-2">
          {navItems.map((item) => {
            const Icon = item.icon
            const isActive = location.pathname === item.path

            return (
              <Link
                key={item.path}
                to={item.path}
                className="relative px-4 py-2 rounded-lg text-sm font-medium transition-colors"
              >
                {isActive && (
                  <motion.div
                    layoutId="nav-pill"
                    className="absolute inset-0 bg-white/10 rounded-lg"
                    transition={{ type: 'spring', bounce: 0.2, duration: 0.6 }}
                  />
                )}
                <span className={`relative flex items-center gap-2 ${isActive ? 'text-white' : 'text-dna-slate hover:text-white'}`}>
                  <Icon className="w-4 h-4" />
                  {item.label}
                </span>
              </Link>
            )
          })}
        </div>

        <div className="flex items-center gap-3">
          {user ? (
            <>
              <span className="text-sm text-dna-slate">{user.username}</span>
              <button
                onClick={logout}
                className="p-2 rounded-lg hover:bg-white/5 text-dna-slate hover:text-white transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </>
          ) : (
            <Link
              to="/auth"
              className="px-4 py-2 rounded-lg bg-gradient-to-r from-dna-cyan to-dna-purple text-white text-sm font-medium hover:opacity-90 transition-opacity"
            >
              Sign In
            </Link>
          )}
        </div>
      </div>
    </nav>
  )
}
