import { create } from 'zustand'
import { dashboardAPI, agentsAPI, chatAPI, resumeAPI, authAPI } from '../services/api'

const useAppStore = create((set, get) => ({
  dashboard: null,
  dashboardLoading: false,
  resume: null,
  resumeLoading: false,
  agentRuns: [],
  agentRunning: null,
  roadmap: null,
  schedule: null,
  chatMessages: [],
  chatLoading: false,

  // Role suggestion state
  suggestedRoles: [],
  pendingSkills: [],
  roleSelecting: false,

  // ── Dashboard ────────────────────────────────────────────────────────────
  fetchDashboard: async () => {
    set({ dashboardLoading: true })
    try {
      const { data } = await dashboardAPI.getData()
      set({ dashboard: data, dashboardLoading: false })
    } catch { set({ dashboardLoading: false }) }
  },

  // ── Resume ───────────────────────────────────────────────────────────────
  fetchResume: async () => {
    set({ resumeLoading: true })
    try {
      const { data } = await resumeAPI.getLatest()
      set({ resume: data, resumeLoading: false })
    } catch { set({ resumeLoading: false }) }
  },
  setResume: (resume) => set({ resume }),

  // ── LangGraph pipeline ───────────────────────────────────────────────────
  runPipeline: async (targetRole = '', weeks = 12, hoursPerWeek = 10) => {
    set({ agentRunning: 'career_pipeline' })
    try {
      const { data } = await agentsAPI.runPipeline(targetRole, weeks, hoursPerWeek)
      if (data.status === 'needs_role_selection') {
        set({
          suggestedRoles: data.suggested_roles || [],
          pendingSkills:  data.all_skills || [],
          agentRunning:   null,
        })
        get().fetchDashboard()
        return { success: true, needsRoleSelection: true, suggestedRoles: data.suggested_roles }
      }
      get().fetchDashboard()
      get().fetchAgentRuns()
      set({ agentRunning: null })
      return { success: true, data }
    } catch (err) {
      set({ agentRunning: null })
      return { success: false, error: err.response?.data?.detail || 'Pipeline failed' }
    }
  },

  // ── Role selection ───────────────────────────────────────────────────────
  selectRole: async (role, weeks = 12, hoursPerWeek = 10) => {
    set({ roleSelecting: true })
    const pendingSkills = get().pendingSkills
    try {
      const { data } = await agentsAPI.selectRole(role, pendingSkills, null, null, weeks, hoursPerWeek)
      set({ roleSelecting: false, suggestedRoles: [], pendingSkills: [] })
      get().fetchDashboard()
      get().fetchAgentRuns()
      get().fetchRoadmap()
      // Sync auth user so career_goal shows immediately
      try {
        const { data: me } = await authAPI.getMe()
        const { default: useAuthStore } = await import('./authStore')
        useAuthStore.getState().setUser(me)
      } catch {}
      return { success: true, data }
    } catch (err) {
      set({ roleSelecting: false })
      return { success: false, error: err.response?.data?.detail || 'Role selection failed' }
    }
  },

  clearSuggestedRoles: () => set({ suggestedRoles: [], pendingSkills: [] }),

  // ── Agent helpers ────────────────────────────────────────────────────────
  fetchAgentRuns: async () => {
    try { const { data } = await agentsAPI.getRuns(); set({ agentRuns: data }) } catch {}
  },
  fetchRoadmap: async () => {
    try { const { data } = await agentsAPI.getLatestRoadmap(); set({ roadmap: data }) } catch {}
  },
  fetchSchedule: async () => {
    try { const { data } = await agentsAPI.getLatestSchedule(); set({ schedule: data }) } catch {}
  },

  // ── Chat ─────────────────────────────────────────────────────────────────
  fetchChatHistory: async () => {
    try { const { data } = await chatAPI.getHistory(); set({ chatMessages: data }) } catch {}
  },
  sendChatMessage: async (message) => {
    const userMsg = { id: Date.now(), role: 'user', content: message, created_at: new Date().toISOString() }
    set(s => ({ chatMessages: [...s.chatMessages, userMsg], chatLoading: true }))
    try {
      const { data } = await chatAPI.sendMessage(message)
      set(s => ({
        chatMessages: [...s.chatMessages, {
          id: Date.now() + 1, role: 'assistant', content: data.response,
          agent_type: data.agent_type, created_at: new Date().toISOString(),
        }],
        chatLoading: false,
      }))
    } catch {
      set(s => ({ chatMessages: s.chatMessages.filter(m => m.id !== userMsg.id), chatLoading: false }))
    }
  },
  clearChat: async () => {
    try { await chatAPI.clearHistory(); set({ chatMessages: [] }) } catch {}
  },
}))

export default useAppStore
