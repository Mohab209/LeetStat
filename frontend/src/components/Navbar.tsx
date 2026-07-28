import { Link, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Dna, Trophy, LogOut, Sun, Moon, Languages } from 'lucide-react'
import { useAuthStore } from '../store/auth'
import { useThemeStore } from '../store/theme'
import { useLanguageStore } from '../store/language'
import { useT } from '../lib/i18n'

export function Navbar() {
  const location = useLocation()
  const { user, logout } = useAuthStore()
  const { theme, toggleTheme } = useThemeStore()
  const { language, toggleLanguage } = useLanguageStore()
  const { t } = useT()

  const navItems = [
    { path: '/', label: t('nav', 'practice'), icon: Dna },
    { path: '/dna', label: t('nav', 'statdna'), icon: Trophy },
  ]

  return (
    <nav className="sticky top-0 z-50 backdrop-blur-xl bg-base/80 border-b border-border-default">
      <div className="max-w-7xl mx-auto px-2 sm:px-6 h-16 flex items-center justify-between gap-0.5 sm:gap-2">
        <Link to="/" className="flex items-center gap-2 sm:gap-3 group shrink-0">
          <div className="relative">
            <div className="w-9 h-9 sm:w-10 sm:h-10 rounded-xl bg-gradient-to-br from-dna-cyan to-dna-purple flex items-center justify-center">
              <Dna className="w-5 h-5 text-primary" />
            </div>
            <div className="absolute inset-0 rounded-xl bg-gradient-to-br from-dna-cyan to-dna-purple blur-lg opacity-50 group-hover:opacity-75 transition-opacity" />
          </div>
          <span className="hidden sm:inline text-xl font-bold bg-gradient-to-r from-dna-cyan via-dna-purple to-dna-amber bg-clip-text text-transparent">
            LeetStat
          </span>
        </Link>

        <div className="flex items-center gap-0.5 sm:gap-2">
          {navItems.map((item) => {
            const Icon = item.icon
            const isActive = location.pathname === item.path

            return (
              <Link
                key={item.path}
                to={item.path}
                className="relative px-2 sm:px-4 py-2 rounded-lg text-sm font-medium transition-colors"
              >
                {isActive && (
                  <motion.div
                    layoutId="nav-pill"
                    className="absolute inset-0 bg-surface-hover-strong rounded-lg"
                    transition={{ type: 'spring', bounce: 0.2, duration: 0.6 }}
                  />
                )}
                <span className={`relative flex items-center gap-2 ${isActive ? 'text-primary' : 'text-secondary hover:text-primary'}`}>
                  <Icon className="w-4 h-4" />
                  <span className="hidden sm:inline">{item.label}</span>
                </span>
              </Link>
            )
          })}
        </div>

        <div className="flex items-center gap-0.5 sm:gap-3 shrink-0">
          <button
            onClick={toggleLanguage}
            className="p-1.5 sm:p-2 rounded-lg hover:bg-surface-hover text-secondary hover:text-primary transition-colors flex items-center gap-1 text-xs font-medium"
            aria-label="Toggle language"
          >
            <Languages className="w-4 h-4" />
            <span className="hidden sm:inline">{language === 'ar' ? 'EN' : 'AR'}</span>
          </button>
          <button
            onClick={toggleTheme}
            className="p-1.5 sm:p-2 rounded-lg hover:bg-surface-hover text-secondary hover:text-primary transition-colors"
            aria-label="Toggle theme"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          {user ? (
            <>
              <span className="hidden md:inline text-sm text-secondary">{user.username}</span>
              <button
                onClick={logout}
                className="p-2 rounded-lg hover:bg-surface-hover text-secondary hover:text-primary transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </>
          ) : (
            <Link
              to="/auth"
              className="px-2 sm:px-4 py-1.5 sm:py-2 rounded-lg bg-gradient-to-r from-dna-cyan to-dna-purple text-primary text-xs sm:text-sm font-medium hover:opacity-90 transition-opacity whitespace-nowrap"
            >
              {t('nav', 'signIn')}
            </Link>
          )}
        </div>
      </div>
    </nav>
  )
}