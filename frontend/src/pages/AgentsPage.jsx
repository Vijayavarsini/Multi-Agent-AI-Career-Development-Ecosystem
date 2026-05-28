import React, { useEffect, useState } from 'react'
import {
  GitMerge, Play,
  Loader2, RefreshCw, Sparkles,
  User, TrendingUp, Map, Calendar
} from 'lucide-react'
import useAppStore from '../store/appStore'
import useAuthStore from '../store/authStore'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import { formatDateTime } from '../utils/date'

// ── Role card inside pipeline result ─────────────────────────────────────────
function SuggestedRoleRow({ role, description, match_percentage, onSelect, isSelecting, isThisSelecting }) {
  return (
    <div className="flex items-center justify-between gap-3 p-3 rounded-xl bg-dark-700 border border-dark-500">
      <div className="flex items-center gap-3 min-w-0">
        <div className="w-10 h-10 rounded-full bg-brand-600/20 border border-brand-500/40 flex items-center justify-center flex-shrink-0">
          <span className="text-xs font-bold text-brand-300">{match_percentage}%</span>
        </div>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-white">{role}</p>
          <p className="text-xs text-gray-400 truncate">{description}</p>
        </div>
      </div>
      <button onClick={() => onSelect(role)} disabled={isSelecting}
        className={`flex-shrink-0 flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold text-white transition-colors
          ${isThisSelecting ? 'bg-brand-500 cursor-wait' : isSelecting ? 'bg-dark-500 text-gray-500 cursor-not-allowed' : 'bg-brand-600 hover:bg-brand-500'}`}>
        {isThisSelecting ? <><Loader2 size={11} className="animate-spin" /> Building…</> : 'Select →'}
      </button>
    </div>
  )
}

// ── Pipeline steps display ────────────────────────────────────────────────────
const STEPS = [
  { icon: User,      label: 'Profile',      desc: 'Parse resume & GitHub' },
  { icon: TrendingUp,label: 'Gap Analysis', desc: 'Detect skill gaps' },
  { icon: Map,       label: 'Strategy',     desc: 'Build roadmap & projects' },
  { icon: Calendar,  label: 'Schedule',     desc: 'Create weekly plan' },
]

function PipelineSteps({ active }) {
  return (
    <div className="flex items-center gap-1 flex-wrap">
      {STEPS.map((step, i) => (
        <React.Fragment key={step.label}>
          <div className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors
            ${active ? 'bg-brand-600/20 text-brand-300 border border-brand-500/30' : 'bg-dark-600 text-gray-400 border border-dark-500'}`}>
            <step.icon size={11} />{step.label}
          </div>
          {i < STEPS.length - 1 && <span className="text-gray-600 text-xs">→</span>}
        </React.Fragment>
      ))}
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function AgentsPage() {
  const {
    agentRuns, agentRunning, fetchAgentRuns,
    fetchRoadmap, fetchSchedule, fetchDashboard,
    runPipeline, selectRole, suggestedRoles, roleSelecting,
    clearSuggestedRoles,
  } = useAppStore()
  const { user } = useAuthStore()

  const [targetRole, setTargetRole]   = useState('')
  const [weeks, setWeeks]             = useState(12)
  const [hoursPerWeek, setHoursPerWeek] = useState(10)
  const [selectingRole, setSelectingRole] = useState(null)

  useEffect(() => { fetchAgentRuns() }, [])

  const isRunning = agentRunning === 'career_pipeline'

  const handleRun = async () => {
    clearSuggestedRoles()
    const toastId = toast.loading('Running career pipeline…')
    const result = await runPipeline(targetRole.trim(), weeks, hoursPerWeek)
    toast.dismiss(toastId)

    if (result?.success) {
      if (result.needsRoleSelection) {
        toast.success('Skills analysed! Choose your target role below.')
      } else {
        toast.success('Career pipeline complete! Dashboard & roadmap updated.')
        fetchRoadmap(); fetchSchedule()
      }
    } else if (result?.error) {
      toast.error(result.error)
    }
  }

  const handleSelectRole = async (role) => {
    setSelectingRole(role)
    const toastId = toast.loading(`Building plan for "${role}"…`)
    const result = await selectRole(role, weeks, hoursPerWeek)
    toast.dismiss(toastId)
    setSelectingRole(null)
    if (result.success) {
      toast.success(`🎉 Roadmap ready for "${role}"! Check your dashboard.`)
      fetchRoadmap(); fetchSchedule()
    } else {
      toast.error(result.error || 'Role selection failed')
    }
  }

  const lastPipelineRun = agentRuns.find(r => r.agent_name === 'career_pipeline')

  return (
    <div className="space-y-6">

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold text-white flex items-center gap-2">
            <GitMerge size={22} className="text-brand-400" /> Career Pipeline
          </h1>
          <p className="text-gray-400 mt-1">
            {!user?.career_goal && (
              <span className="text-accent-yellow ml-2">
                Leave the role blank to get AI-suggested roles based on your skills.
              </span>
            )}
          </p>
        </div>
        <button onClick={fetchAgentRuns} className="btn-ghost flex items-center gap-2">
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* Pipeline card */}
      <div className="card border border-brand-500/30 bg-gradient-to-br from-brand-900/10 to-dark-700">

        {/* Badge + title */}
        <div className="flex items-center gap-3 mb-4">
          <div className="w-11 h-11 rounded-xl bg-brand-600/20 flex items-center justify-center">
            <GitMerge size={20} className="text-brand-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-display font-semibold text-white">Career Pipeline</h2>
              <span className="badge bg-brand-600/20 text-brand-300 border border-brand-500/30 text-[10px]">
                <Sparkles size={9} className="inline mr-1" />Powered by LangGraph
              </span>
            </div>
            <p className="text-gray-400 text-sm mt-0.5">
              Runs all 4 agents as a coordinated state graph. Each node feeds the next.
            </p>
          </div>
        </div>

        {/* Steps */}
        <PipelineSteps active={isRunning} />

        {/* Inputs */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-5">
          <div className="sm:col-span-1">
            <label className="label">Target Role <span className="text-gray-600">(optional)</span></label>
            <input type="text" className="input" placeholder="e.g. ML Engineer (blank = suggest)"
              value={targetRole} onChange={e => setTargetRole(e.target.value)} disabled={isRunning} />
          </div>
          <div>
            <label className="label">Duration (weeks)</label>
            <input type="number" className="input" value={weeks} min={4} max={52}
              onChange={e => setWeeks(Number(e.target.value))} disabled={isRunning} />
          </div>
          <div>
            <label className="label">Hours / week</label>
            <input type="number" className="input" value={hoursPerWeek} min={1} max={40}
              onChange={e => setHoursPerWeek(Number(e.target.value))} disabled={isRunning} />
          </div>
        </div>

        {/* Last run info */}
        {lastPipelineRun && (
          <p className="text-xs text-gray-500 mt-3">
            Last run:{' '}
            <span className={lastPipelineRun.status === 'completed' ? 'text-accent-green' : 'text-accent-red'}>
              {lastPipelineRun.status}
            </span>
            {' · '}{formatDateTime(lastPipelineRun.completed_at || lastPipelineRun.created_at)}
            {lastPipelineRun.duration_seconds && ` · ${lastPipelineRun.duration_seconds.toFixed(1)}s`}
          </p>
        )}

        {/* Run button */}
        <div className="mt-4 flex items-center gap-3">
          <button onClick={handleRun} disabled={isRunning}
            className="btn-primary flex items-center gap-2">
            {isRunning
              ? <><Loader2 size={16} className="animate-spin" /> Running pipeline…</>
              : <><Play size={16} /> Run Career Pipeline</>}
          </button>
          {isRunning && (
            <p className="text-xs text-gray-400 animate-pulse">
              This takes ~15–30s. Please wait…
            </p>
          )}
        </div>

        {/* Suggested roles (returned after pipeline with no role) */}
        {suggestedRoles.length > 0 && (
          <div className="mt-5 pt-5 border-t border-dark-500 space-y-3">
            <p className="text-sm font-semibold text-brand-300 flex items-center gap-2">
              <Sparkles size={14} /> AI suggested these roles based on your skills — choose one:
            </p>
            {suggestedRoles.map(s => (
              <SuggestedRoleRow key={s.role} {...s}
                onSelect={handleSelectRole}
                isSelecting={!!selectingRole || roleSelecting}
                isThisSelecting={selectingRole === s.role} />
            ))}
          </div>
        )}
      </div>

      {/* What this pipeline does */}
      <div className="card border border-dark-500">
        <h3 className="font-semibold text-white mb-4">What the Pipeline Does</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { icon: User,       color: 'bg-brand-600/10 text-brand-400',       title: '1. Profiler',     desc: 'Parses your resume and GitHub to extract all skills and experience.' },
            { icon: TrendingUp, color: 'bg-accent-yellow/10 text-accent-yellow', title: '2. Gap Analysis', desc: 'Compares your skills against the target role to find what\'s missing.' },
            { icon: Map,        color: 'bg-accent-green/10 text-accent-green',  title: '3. Strategist',   desc: 'Generates a phased roadmap, project ideas, and certification paths.' },
            { icon: Calendar,   color: 'bg-accent-cyan/10 text-accent-cyan',    title: '4. Scheduler',    desc: 'Builds a weekly study schedule optimised for your available hours.' },
          ].map(item => (
            <div key={item.title} className="flex flex-col gap-2">
              <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${item.color.split(' ')[0]}`}>
                <item.icon size={16} className={item.color.split(' ')[1]} />
              </div>
              <p className="text-sm font-semibold text-white">{item.title}</p>
              <p className="text-xs text-gray-400 leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </div>

    </div>
  )
}
