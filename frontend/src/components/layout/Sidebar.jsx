import React from 'react'
import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Upload, Bot, Map, MessageSquare,
  User, ChevronLeft, Zap
} from 'lucide-react'

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/upload', icon: Upload, label: 'Upload Resume' },
  { to: '/agents', icon: Bot, label: 'AI Agents' },
  { to: '/roadmap', icon: Map, label: 'Roadmap' },
  { to: '/chat', icon: MessageSquare, label: 'Career Chat' },
  { to: '/profile', icon: User, label: 'Profile' },
]

export default function Sidebar({ isOpen, onToggle }) {
  return (
    <aside
      className={`${isOpen ? 'w-60' : 'w-16'} bg-dark-800 border-r border-dark-500 transition-all duration-300 flex flex-col flex-shrink-0`}
    >
      {/* Logo */}
      <div className="h-16 flex items-center px-4 border-b border-dark-500">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-brand-500 to-accent-cyan flex items-center justify-center flex-shrink-0">
            <Zap size={16} className="text-white" />
          </div>
          {isOpen && (
            <span className="font-display font-bold text-white truncate text-sm">
              CareerOS
            </span>
          )}
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-4 px-2 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-150 group ${
                isActive
                  ? 'bg-brand-600/20 text-brand-400 border border-brand-600/30'
                  : 'text-gray-400 hover:text-gray-100 hover:bg-dark-600'
              }`
            }
          >
            <Icon size={18} className="flex-shrink-0" />
            {isOpen && <span className="text-sm font-medium truncate">{label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* Toggle */}
      <button
        onClick={onToggle}
        className="m-3 p-2 rounded-xl hover:bg-dark-600 text-gray-500 hover:text-gray-300 transition-colors flex items-center justify-center"
      >
        <ChevronLeft size={16} className={`transition-transform duration-300 ${isOpen ? '' : 'rotate-180'}`} />
      </button>
    </aside>
  )
}
