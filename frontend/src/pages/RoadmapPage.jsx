import React, { useEffect, useState } from 'react'
import {
  Map, Download, Award, FolderGit2, CheckCircle2,
  Circle, ChevronDown, ChevronUp, ExternalLink, Loader2,
  Clock, BookOpen, Flag, Link as LinkIcon, AlertCircle
} from 'lucide-react'
import useAppStore from '../store/appStore'
import { exportAPI } from '../services/api'
import toast from 'react-hot-toast'
import { Link } from 'react-router-dom'

// ── Safe data extractors ──────────────────────────────────────────────────────
const safeArr = (v) => (Array.isArray(v) ? v : [])
const safeStr = (v, fb = '') => (typeof v === 'string' ? v : fb)

// ── Week card ─────────────────────────────────────────────────────────────────
function WeekCard({ week }) {
  const [open, setOpen] = useState(false)
  const resources = safeArr(week.resources)
  const tasks     = safeArr(week.tasks)

  return (
    <div className="bg-dark-600 rounded-xl border border-dark-400">
      <button onClick={() => setOpen(!open)} className="w-full flex items-center justify-between p-4">
        <div className="flex items-center gap-3 text-left">
          <div className="w-7 h-7 rounded-lg bg-brand-600/20 flex items-center justify-center flex-shrink-0">
            <span className="text-xs font-bold text-brand-400">{week.week}</span>
          </div>
          <div>
            <h4 className="text-sm font-medium text-white">
              Week {week.week}{week.theme ? `: ${week.theme}` : ''}
            </h4>
            <p className="text-xs text-gray-500 mt-0.5">
              {tasks.length} task{tasks.length !== 1 ? 's' : ''}
              {resources.length > 0 ? ` · ${resources.length} resource${resources.length !== 1 ? 's' : ''}` : ''}
              {week.hours_required ? ` · ${week.hours_required}h` : ''}
            </p>
          </div>
        </div>
        {open ? <ChevronUp size={14} className="text-gray-500 flex-shrink-0" /> : <ChevronDown size={14} className="text-gray-500 flex-shrink-0" />}
      </button>

      {open && (
        <div className="px-4 pb-4 space-y-3 border-t border-dark-500 pt-3">
          {tasks.length > 0 && (
            <ul className="space-y-1.5">
              {tasks.map((task, i) => (
                <li key={i} className="text-xs text-gray-300 flex items-start gap-2">
                  <Circle size={6} className="mt-1.5 flex-shrink-0 text-gray-500" />
                  {safeStr(task, String(task))}
                </li>
              ))}
            </ul>
          )}

          {week.project && (
            <div className="flex items-start gap-2 bg-accent-cyan/5 border border-accent-cyan/20 rounded-lg p-2.5">
              <FolderGit2 size={13} className="text-accent-cyan mt-0.5 flex-shrink-0" />
              <p className="text-xs text-accent-cyan font-medium">Build: {week.project}</p>
            </div>
          )}

          {resources.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-xs font-medium text-gray-400 flex items-center gap-1.5">
                <BookOpen size={11} /> Resources
              </p>
              {resources.map((res, ri) => {
                if (!res) return null
                let url = ''
                let title = ''
                let isFree = false
                let isVideo = false

                if (typeof res === 'string') {
                  title = res.trim()
                  url = /^https?:\/\//i.test(title)
                    ? title
                    : `https://www.google.com/search?q=${encodeURIComponent(title)}`
                } else {
                  url = safeStr(res.url || res.link)
                  title = safeStr(res.title || res.name || url || 'Resource')
                  isFree = !!res.free
                  isVideo = res.type === 'video' || /youtube/i.test(title)
                  if (!url) {
                    const q = encodeURIComponent(title)
                    url = isVideo
                      ? `https://www.youtube.com/results?search_query=${q}`
                      : `https://www.google.com/search?q=${q}`
                  }
                }
                return (
                  <div key={ri} className="flex items-center gap-2">
                    <a href={url} target="_blank" rel="noreferrer"
                      className="flex items-center gap-2 text-xs text-brand-400 hover:text-brand-300 transition-colors group">
                      <ExternalLink size={11} className="flex-shrink-0" />
                      <span className="underline underline-offset-2 group-hover:no-underline">{title}</span>
                      {isFree && (
                        <span className="px-1.5 py-0.5 rounded text-accent-green bg-accent-green/10 border border-accent-green/20 text-[10px] font-medium">Free</span>
                      )}
                    </a>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ── Phase card ────────────────────────────────────────────────────────────────
function PhaseCard({ phase }) {
  const [open, setOpen] = useState(phase.phase === 1)
  const goals       = safeArr(phase.goals)
  const weeklyTasks = safeArr(phase.weekly_tasks)

  return (
    <div className="card border border-dark-500">
      <button onClick={() => setOpen(!open)} className="w-full flex items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="w-10 h-10 rounded-xl bg-brand-600/20 flex items-center justify-center flex-shrink-0">
            <span className="font-display font-bold text-brand-400">{phase.phase}</span>
          </div>
          <div className="text-left">
            <h3 className="font-display font-semibold text-white">{safeStr(phase.title, `Phase ${phase.phase}`)}</h3>
            <p className="text-gray-500 text-sm">{safeStr(phase.weeks, '')}</p>
          </div>
        </div>
        {open ? <ChevronUp size={16} className="text-gray-400 flex-shrink-0" /> : <ChevronDown size={16} className="text-gray-400 flex-shrink-0" />}
      </button>

      {open && (
        <div className="mt-5 space-y-4">
          {phase.focus && (
            <p className="text-gray-400 text-sm bg-dark-600 rounded-xl p-3">
              <span className="text-gray-300 font-medium">Focus: </span>{phase.focus}
            </p>
          )}
          {goals.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-2">Goals</h4>
              <ul className="space-y-1.5">
                {goals.map((g, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-gray-300">
                    <CheckCircle2 size={14} className="text-accent-green mt-0.5 flex-shrink-0" />
                    {safeStr(g, String(g))}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {weeklyTasks.map((week, wi) => (
            <WeekCard key={week.week ?? wi} week={week} />
          ))}
        </div>
      )}
    </div>
  )
}

// ── Milestones ────────────────────────────────────────────────────────────────
function MilestonesBar({ milestones }) {
  const ms = safeArr(milestones)
  if (!ms.length) return null
  return (
    <div className="card">
      <h3 className="font-display font-semibold text-white mb-6 flex items-center gap-2">
        <Flag size={16} className="text-brand-400" /> Key Milestones
      </h3>
      <div className="relative">
        <div className="absolute top-5 left-8 right-8 h-0.5 bg-dark-400 z-0" />
        <div className="relative z-10 flex justify-between gap-2">
          {ms.map((m, i) => (
            <div key={i} className="flex flex-col items-center text-center flex-1 min-w-0">
              <div className="w-10 h-10 rounded-full bg-brand-600/25 border-2 border-brand-500/60 flex items-center justify-center mb-3 flex-shrink-0">
                <span className="text-xs font-bold text-brand-300">W{m.week ?? (i + 1)}</span>
              </div>
              <p className="text-xs text-gray-300 font-medium leading-tight px-1 line-clamp-3">
                {safeStr(m.milestone || m.title || m.description, `Milestone ${i + 1}`)}
              </p>
              {m.deliverable && (
                <p className="text-xs text-gray-500 mt-1 italic line-clamp-2">{m.deliverable}</p>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

// ── Certification card ────────────────────────────────────────────────────────
function CertCard({ cert }) {
  const url = safeStr(cert.link || cert.url)
  const isUrl = url.startsWith('http') && !url.includes('...')
  return (
    <div className="bg-dark-600 border border-dark-400 rounded-xl p-4 flex flex-col gap-2">
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-gray-200 leading-tight">{cert.name}</p>
          <p className="text-xs text-gray-500 mt-0.5">{cert.provider}</p>
        </div>
        <div className="flex flex-col items-end gap-1 flex-shrink-0">
          {cert.free
            ? <span className="badge bg-accent-green/15 text-accent-green border border-accent-green/20">Free</span>
            : cert.cost && <span className="text-xs text-gray-400">{cert.cost}</span>}
          {cert.relevance && (
            <span className={`badge ${cert.relevance === 'high' ? 'bg-brand-600/15 text-brand-300' : 'bg-dark-500 text-gray-500'}`}>
              {cert.relevance}
            </span>
          )}
        </div>
      </div>
      {cert.why_valuable && <p className="text-xs text-gray-400 leading-relaxed">{cert.why_valuable}</p>}
      {isUrl && (
        <a href={url} target="_blank" rel="noreferrer"
          className="mt-1 flex items-center gap-1.5 text-xs font-medium text-brand-400 hover:text-brand-300 transition-colors">
          <ExternalLink size={11} /> View certification →
        </a>
      )}
    </div>
  )
}

// ── Project card ──────────────────────────────────────────────────────────────
function ProjectCard({ project }) {
  const diffColor = {
    beginner:     'text-accent-green  bg-accent-green/10  border-accent-green/20',
    intermediate: 'text-accent-yellow bg-accent-yellow/10 border-accent-yellow/20',
    advanced:     'text-accent-red    bg-accent-red/10    border-accent-red/20',
  }
  const techStack = safeArr(project.tech_stack)
  return (
    <div className="bg-dark-600 border border-dark-400 rounded-xl p-4">
      <div className="flex items-start justify-between gap-2 mb-3">
        <div>
          <p className="text-sm font-semibold text-gray-200">
            {project.order != null ? `${project.order}. ` : ''}{project.title}
          </p>
          <span className={`badge border mt-1 ${diffColor[project.difficulty] || diffColor.beginner}`}>
            {project.difficulty || 'beginner'}
          </span>
        </div>
        {project.estimated_hours && (
          <span className="text-xs text-gray-500 flex items-center gap-1 flex-shrink-0">
            <Clock size={11} />{project.estimated_hours}h
          </span>
        )}
      </div>
      {project.description && <p className="text-xs text-gray-400 leading-relaxed mb-3">{project.description}</p>}
      {techStack.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {techStack.map((t, i) => <span key={i} className="badge bg-dark-500 text-gray-400 text-xs">{t}</span>)}
        </div>
      )}
    </div>
  )
}

// ── Main ──────────────────────────────────────────────────────────────────────
export default function RoadmapPage() {
  const { roadmap, fetchRoadmap } = useAppStore()
  const [activeTab, setActiveTab] = useState('roadmap')
  const [downloading, setDownloading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetchRoadmap().catch(e => setError(String(e)))
  }, [])

  const downloadPdf = async () => {
    setDownloading(true)
    try {
      const { data } = await exportAPI.downloadRoadmapPdf()
      const url = URL.createObjectURL(new Blob([data]))
      Object.assign(document.createElement('a'), { href: url, download: 'career_roadmap.pdf' }).click()
      URL.revokeObjectURL(url)
      toast.success('Roadmap downloaded!')
    } catch { toast.error('Download failed') }
    finally { setDownloading(false) }
  }


  // Empty state
  if (!roadmap) {
    return (
      <div className="flex flex-col items-center justify-center h-96 text-center">
        <Map size={48} className="text-gray-600 mb-4" />
        <h2 className="font-display text-xl font-semibold text-white mb-2">No Roadmap Yet</h2>
        <p className="text-gray-400 mb-6 max-w-sm">
          Run the Career Pipeline from the Agents page to generate your personalised learning roadmap.
        </p>
        <Link to="/agents" className="btn-primary flex items-center gap-2">
          <Map size={16} /> Go to Agents
        </Link>
      </div>
    )
  }

  // Safely extract content — guard every field
  const content      = roadmap.content && typeof roadmap.content === 'object' ? roadmap.content : {}
  const roadmapData  = content.roadmap  && typeof content.roadmap  === 'object' ? content.roadmap  : {}
  const projectsRaw  = content.projects && typeof content.projects === 'object' ? content.projects : {}
  const certsRaw     = content.certifications && typeof content.certifications === 'object' ? content.certifications : {}

  const phases       = safeArr(roadmapData.phases)
  const milestones   = safeArr(roadmapData.milestones)
  const projectsList = safeArr(projectsRaw.projects  || projectsRaw)
  const certsList    = safeArr(certsRaw.certifications || certsRaw)
  const totalWeeks   = Number(roadmap.weeks || roadmapData.weeks || 0)

  const milestonesInRange = totalWeeks > 0
    ? milestones.filter(m => typeof m?.week !== 'number' || m.week <= totalWeeks)
    : milestones
  const milestonesLimited = totalWeeks > 0 && milestonesInRange.length > totalWeeks
    ? milestonesInRange.slice(0, totalWeeks)
    : milestonesInRange

  const tabs = [
    { id: 'roadmap',  label: `Roadmap`,                           icon: Map },
    { id: 'projects', label: `Projects (${projectsList.length})`, icon: FolderGit2 },
    { id: 'certs',    label: `Certs (${certsList.length})`,       icon: Award },
  ]

  return (
    <div className="space-y-6">

      {/* Header */}
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="font-display text-2xl font-bold text-white flex items-center gap-2">
            <Map size={24} className="text-accent-green" />
            {roadmap.title || 'Career Roadmap'}
          </h1>
          <p className="text-gray-400 mt-1">
            Target: <span className="text-brand-400">{roadmap.target_role}</span>
            <span className="mx-2 text-gray-600">·</span>{roadmap.weeks} weeks
          </p>
        </div>
        <div className="flex gap-2 flex-shrink-0">
          <button onClick={downloadPdf} disabled={downloading} className="btn-primary flex items-center gap-2 text-sm">
            {downloading ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
            Export PDF
          </button>
        </div>
      </div>

      {/* Overview */}
      {roadmapData.overview && (
        <div className="card border-brand-600/20 bg-brand-600/5">
          <p className="text-gray-300 text-sm leading-relaxed">{roadmapData.overview}</p>
        </div>
      )}

      {/* Milestones */}
      {milestonesLimited.length > 0 && <MilestonesBar milestones={milestonesLimited} />}

      {/* Tabs */}
      <div className="flex gap-1 bg-dark-700 p-1 rounded-xl border border-dark-500 w-fit">
        {tabs.map(tab => (
          <button key={tab.id} onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all
              ${activeTab === tab.id ? 'bg-brand-600 text-white shadow' : 'text-gray-400 hover:text-gray-200'}`}>
            <tab.icon size={14} />{tab.label}
          </button>
        ))}
      </div>

      {/* Tab content */}
      {activeTab === 'roadmap' && (
        <div className="space-y-4">
          {phases.length > 0
            ? phases.map((phase, i) => <PhaseCard key={phase.phase ?? i} phase={phase} />)
            : (
              <div className="text-center py-16 text-gray-500">
                <AlertCircle size={32} className="mx-auto mb-3 opacity-40" />
                <p>No roadmap phases found.</p>
                <Link to="/agents" className="btn-primary inline-block mt-3 px-5 py-2">Re-run Pipeline</Link>
              </div>
            )}
        </div>
      )}

      {activeTab === 'projects' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {projectsList.length > 0
            ? projectsList.map((p, i) => <ProjectCard key={i} project={p} />)
            : <p className="text-gray-500 col-span-2 text-center py-10">No projects data yet.</p>}
        </div>
      )}

      {activeTab === 'certs' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {certsList.length > 0
            ? certsList.map((c, i) => <CertCard key={i} cert={c} />)
            : <p className="text-gray-500 col-span-2 text-center py-10">No certifications data yet.</p>}
        </div>
      )}
    </div>
  )
}
