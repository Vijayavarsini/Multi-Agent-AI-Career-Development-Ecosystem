import React, { useEffect, useState } from 'react'
import {
  Zap, TrendingUp, Target, GitBranch, AlertCircle,
  CheckCircle2, Clock, BarChart3, BookOpen, RefreshCw,
  Sparkles, ChevronRight, Loader2, ArrowRight, Trophy, Map, Award, X
} from 'lucide-react'
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, Tooltip } from 'recharts'
import useAppStore from '../store/appStore'
import useAuthStore from '../store/authStore'
import { Link } from 'react-router-dom'
import { formatDateTime } from '../utils/date'

const agentNames = {
  profiler: '🎯 Profiler', market_scout: '📊 Market Scout',
  strategist: '🗺️ Strategist', scheduler: '📅 Scheduler',
  career_pipeline: '🔗 Career Pipeline',
}

// ── Match ring ────────────────────────────────────────────────────────────────
const MatchRing = ({ pct }) => {
  const color = pct >= 85 ? '#10b981' : pct >= 75 ? '#6366f1' : '#f59e0b'
  const r = 22, circ = 2 * Math.PI * r
  return (
    <div className="relative w-14 h-14 flex-shrink-0">
      <svg viewBox="0 0 56 56" className="w-full h-full -rotate-90">
        <circle cx="28" cy="28" r={r} fill="none" stroke="#2d2d42" strokeWidth="5" />
        <circle cx="28" cy="28" r={r} fill="none" stroke={color} strokeWidth="5"
          strokeDasharray={circ} strokeDashoffset={circ * (1 - pct / 100)} strokeLinecap="round" />
      </svg>
      <span className="absolute inset-0 flex items-center justify-center text-xs font-bold text-white">{pct}%</span>
    </div>
  )
}

// ── Role suggestion card ──────────────────────────────────────────────────────
const RoleCard = ({ role, description, match_percentage, onSelect, isSelecting, isThisSelecting }) => (
  <div className="group rounded-2xl border border-dark-500 bg-dark-700 hover:border-brand-500/60 hover:bg-dark-600 transition-all p-4 flex gap-4 items-center">
    <MatchRing pct={match_percentage} />
    <div className="flex-1 min-w-0">
      <h3 className="font-semibold text-white text-sm mb-0.5 group-hover:text-brand-300 transition-colors">{role}</h3>
      <p className="text-gray-400 text-xs leading-relaxed">{description}</p>
    </div>
    <button onClick={() => onSelect(role)} disabled={isSelecting}
      className={`flex-shrink-0 flex items-center gap-1.5 px-4 py-2 rounded-xl text-white text-xs font-semibold transition-colors
        ${isThisSelecting ? 'bg-brand-500 cursor-wait'
          : isSelecting   ? 'bg-dark-500 text-gray-500 cursor-not-allowed'
          : 'bg-brand-600 hover:bg-brand-500'}`}>
      {isThisSelecting ? <><Loader2 size={12} className="animate-spin" /> Building…</> : <><ChevronRight size={12} /> Choose</>}
    </button>
  </div>
)

// ── Role suggestion panel ─────────────────────────────────────────────────────
const SuggestionPanel = ({ suggestions, onSelect, isSelecting, selectingRole, onDismiss }) => (
  <div className="card border border-brand-500/30 bg-gradient-to-br from-brand-900/20 to-dark-700">
    <div className="flex items-start justify-between mb-3">
      <div className="flex items-center gap-3">
        <div className="w-9 h-9 rounded-xl bg-brand-600/20 flex items-center justify-center">
          <Sparkles size={18} className="text-brand-400" />
        </div>
        <div>
          <h2 className="font-display font-semibold text-white">Discover Your Target Role</h2>
          <p className="text-gray-400 text-xs">Based on your resume &amp; GitHub skills</p>
        </div>
      </div>
      {onDismiss && (
        <button onClick={onDismiss} className="text-gray-600 hover:text-gray-300 p-1"><X size={14} /></button>
      )}
    </div>
    <p className="text-sm text-gray-300 mb-4">
      We found <strong className="text-white">{suggestions.length} great matches</strong> for your skills.
      Choose a role to get your personalised skill gap analysis, roadmap, and weekly schedule:
    </p>
    <div className="space-y-3">
      {suggestions.map(s => (
        <RoleCard key={s.role} {...s}
          onSelect={onSelect} isSelecting={isSelecting} isThisSelecting={selectingRole === s.role} />
      ))}
    </div>
    <p className="text-xs text-gray-500 mt-4 text-center">
      You can update your goal anytime from the <strong className="text-gray-400">Profile</strong> page.
    </p>
  </div>
)

// ── Next step card ────────────────────────────────────────────────────────────
const NextCard = ({ icon: Icon, title, desc, to, color }) => (
  <Link to={to} className="card-hover flex items-start gap-3 group">
    <div className={`w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0 ${color}`}>
      <Icon size={16} className="text-white" />
    </div>
    <div className="flex-1 min-w-0">
      <p className="text-sm font-semibold text-white group-hover:text-brand-300 transition-colors">{title}</p>
      <p className="text-xs text-gray-400 mt-0.5">{desc}</p>
    </div>
    <ArrowRight size={14} className="text-gray-600 group-hover:text-brand-400 mt-1 flex-shrink-0 transition-colors" />
  </Link>
)

// ── Main dashboard ────────────────────────────────────────────────────────────
export default function DashboardPage() {
  const {
    dashboard, dashboardLoading, fetchDashboard,
    suggestedRoles, roleSelecting, agentRunning,
    selectRole, runPipeline, clearSuggestedRoles,
    pendingSkills,
  } = useAppStore()
  const { user } = useAuthStore()

  const [selectingRole, setSelectingRole]       = useState(null)
  const [selectionSuccess, setSelectionSuccess] = useState(null)
  const [dismissed, setDismissed]               = useState(false)

  useEffect(() => { fetchDashboard() }, [])

  const currentGoal = (user?.career_goal || '').trim()
  const hasGoal = currentGoal && !['none', 'set goal', 'not set', ''].includes(currentGoal.toLowerCase())

  // Suggestions come from the store (just returned by pipeline) OR from dashboard API (no goal set)
  // NEVER show when user already has a goal AND it wasn't just returned by the pipeline in this session
  const storeSuggestions = suggestedRoles || []
  const apiSuggestions   = (!hasGoal && dashboard?.suggested_roles) ? dashboard.suggested_roles : []
  const activeSuggestions = storeSuggestions.length > 0 ? storeSuggestions : apiSuggestions

  // Show panel only when: has suggestions AND not dismissed
  const showPanel = !dismissed && activeSuggestions.length > 0

  const handleSelectRole = async (role) => {
    setSelectingRole(role)
    const result = await selectRole(role)
    setSelectingRole(null)
    if (result.success) {
      setSelectionSuccess(role)
      setDismissed(true)
      clearSuggestedRoles()
      setTimeout(() => setSelectionSuccess(null), 6000)
    } else {
      alert(result.error || 'Role selection failed. Please try again.')
    }
  }

  const stats = [
    { label: 'Total Skills',  value: dashboard?.total_skills || 0,        icon: BarChart3,   color: 'text-brand-400',     bg: 'bg-brand-600/10' },
    { label: 'Skill Gaps',    value: dashboard?.skill_gaps?.length || 0,  icon: AlertCircle, color: 'text-accent-yellow', bg: 'bg-accent-yellow/10' },
    { label: 'GitHub Repos',  value: dashboard?.github_repos_count || 0,  icon: GitBranch,   color: 'text-accent-cyan',   bg: 'bg-accent-cyan/10' },
    { label: 'Readiness',     value: `${dashboard?.roadmap_progress || 0}%`, icon: TrendingUp, color: 'text-accent-green', bg: 'bg-accent-green/10' },
  ]

  const radarData = (dashboard?.skill_radar || []).map(s => ({ subject: s.skill, A: s.level, fullMark: 100 }))

  if (dashboardLoading && !dashboard) {
    return <div className="flex items-center justify-center h-64"><RefreshCw size={24} className="animate-spin text-brand-400" /></div>
  }

  return (
    <div className="space-y-6">

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">
            Welcome back, {user?.name?.split(' ')[0]} 👋
          </h1>
          <p className="text-gray-400 mt-1">
            {hasGoal
              ? <>Working towards: <span className="text-brand-400 font-medium">{currentGoal}</span></>
              : 'Run the Career Pipeline to discover your ideal role'}
          </p>
        </div>
        <button onClick={fetchDashboard} className="btn-ghost flex items-center gap-2">
          <RefreshCw size={16} className={dashboardLoading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>

      {/* Success banner */}
      {selectionSuccess && (
        <div className="bg-accent-green/10 border border-accent-green/30 rounded-xl p-4 flex items-center gap-3">
          <CheckCircle2 size={16} className="text-accent-green flex-shrink-0" />
          <p className="text-sm text-gray-300">
            🎉 Role set to <strong className="text-white">{selectionSuccess}</strong>!
            Your skill gaps, roadmap, and schedule are ready.{' '}
            <Link to="/roadmap" className="text-brand-400 hover:underline">View roadmap →</Link>
          </p>
        </div>
      )}

      {/* Role suggestion panel — only when no goal set */}
      {showPanel && (
        <SuggestionPanel
          suggestions={activeSuggestions}
          onSelect={handleSelectRole}
          isSelecting={!!selectingRole || roleSelecting}
          selectingRole={selectingRole}
          onDismiss={() => { setDismissed(true); clearSuggestedRoles() }}
        />
      )}

      {/* Prompt to run pipeline when no goal and no suggestions yet */}
      {!hasGoal && !showPanel && !selectionSuccess && (
        <div className="card border border-brand-500/20 bg-brand-900/10 text-center py-8">
          <Sparkles size={28} className="mx-auto mb-3 text-brand-400" />
          <h3 className="font-semibold text-white mb-1">Get Your Career Roadmap</h3>
          <p className="text-gray-400 text-sm mb-4 max-w-sm mx-auto">
            Run the Career Pipeline to analyse your skills and get personalised role suggestions.
          </p>
          <Link to="/agents" className="btn-primary inline-flex items-center gap-2">
            <Zap size={14} /> Go to Pipeline
          </Link>
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map(stat => (
          <div key={stat.label} className="card-hover">
            <div className={`w-10 h-10 rounded-xl ${stat.bg} flex items-center justify-center mb-3`}>
              <stat.icon size={20} className={stat.color} />
            </div>
            <p className="text-2xl font-display font-bold text-white">{stat.value}</p>
            <p className="text-gray-400 text-sm mt-1">{stat.label}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Skill radar */}
        <div className="card">
          <h2 className="font-display font-semibold text-white mb-1 flex items-center gap-2">
            <BarChart3 size={18} className="text-brand-400" /> Skill Radar
          </h2>
          {hasGoal && <p className="text-xs text-gray-500 mb-3">For: <span className="text-brand-400">{currentGoal}</span></p>}
          {radarData.length > 0 ? (
            <ResponsiveContainer width="100%" height={260}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="#2d2d42" />
                <PolarAngleAxis dataKey="subject" tick={{ fill: '#9ca3af', fontSize: 11 }} />
                <Radar name="Skills" dataKey="A" stroke="#6366f1" fill="#6366f1" fillOpacity={0.25} />
                <Tooltip contentStyle={{ background: '#16161f', border: '1px solid #2d2d42', borderRadius: 8 }} labelStyle={{ color: '#f1f5f9' }} />
              </RadarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-60 flex flex-col items-center justify-center text-gray-500">
              <BookOpen size={32} className="mb-3 opacity-40" />
              <p className="text-sm text-center">Upload resume &amp; run pipeline to see skill radar</p>
              <Link to="/upload" className="btn-primary text-sm mt-3 px-4 py-1.5">Upload Resume</Link>
            </div>
          )}
        </div>

        {/* Skill gaps */}
        <div className="card">
          <h2 className="font-display font-semibold text-white mb-1 flex items-center gap-2">
            <Target size={18} className="text-accent-yellow" /> Skill Gaps to Fill
          </h2>
          {hasGoal && <p className="text-xs text-gray-500 mb-3">For: <span className="text-brand-400">{currentGoal}</span></p>}
          {dashboard?.skill_gaps?.length ? (
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {dashboard.skill_gaps.slice(0, 10).map((gap, i) => (
                <div key={i} className="flex items-center gap-3 p-2.5 rounded-lg bg-dark-600">
                  <AlertCircle size={14} className="text-accent-yellow flex-shrink-0" />
                  <span className="text-sm text-gray-300">{gap}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="h-60 flex flex-col items-center justify-center text-gray-500">
              <CheckCircle2 size={32} className="mb-3 opacity-40" />
              <p className="text-sm text-center">
                {(dashboard?.total_skills || 0) > 0 ? 'No gaps detected for this role! 🎉' : 'Run the pipeline to detect skill gaps'}
              </p>
              <Link to="/agents" className="btn-primary text-sm mt-3 px-4 py-1.5">Run Pipeline</Link>
            </div>
          )}
        </div>
      </div>

      {/* Next steps (only when roadmap exists) */}
      {hasGoal && (dashboard?.roadmap_progress || 0) > 0 && (
        <div>
          <h2 className="font-display font-semibold text-white mb-3 flex items-center gap-2">
            <Trophy size={16} className="text-accent-yellow" /> Continue Your Journey
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <NextCard icon={Map}   title="View Roadmap"   desc="Your weekly learning plan"  to="/roadmap" color="bg-brand-600" />
            <NextCard icon={Award} title="Certifications" desc="Boost your credentials"     to="/roadmap" color="bg-purple-600" />
            <NextCard icon={Zap}   title="Re-run Pipeline" desc="Refresh your analysis"     to="/agents"  color="bg-accent-yellow/80" />
          </div>
        </div>
      )}

      {/* Recent activity */}
      <div className="card">
        <h2 className="font-display font-semibold text-white mb-4 flex items-center gap-2">
          <Zap size={18} className="text-brand-400" /> Recent Agent Activity
        </h2>
        {dashboard?.recent_agent_runs?.length ? (
          <div className="space-y-2">
            {dashboard.recent_agent_runs.slice(0, 8).map(run => (
              <div key={run.id} className="flex items-center justify-between p-3 rounded-xl bg-dark-600 border border-dark-500">
                <div className="flex items-center gap-3">
                  <span className="text-sm font-medium text-gray-200">{agentNames[run.agent_name] || run.agent_name}</span>
                  <span className={`badge border ${
                    run.status === 'completed' ? 'bg-accent-green/20 text-accent-green border-accent-green/30'
                    : run.status === 'running'  ? 'bg-accent-yellow/20 text-accent-yellow border-accent-yellow/30'
                    : 'bg-accent-red/20 text-accent-red border-accent-red/30'}`}>
                    {run.status}
                  </span>
                </div>
                <div className="flex items-center gap-3 text-xs text-gray-500">
                  {run.duration_seconds && <span className="flex items-center gap-1"><Clock size={12} />{run.duration_seconds.toFixed(1)}s</span>}
                  <span>{formatDateTime(run.completed_at || run.created_at)}</span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="py-12 text-center text-gray-500">
            <Zap size={32} className="mx-auto mb-3 opacity-30" />
            <p>No agents have run yet.</p>
            <Link to="/agents" className="btn-primary inline-block mt-3 px-6 py-2">Launch Pipeline</Link>
          </div>
        )}
      </div>
    </div>
  )
}
