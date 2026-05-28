import axios from 'axios'

const api = axios.create({ baseURL: '/api', timeout: 120000 })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (r) => r,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  getMe: () => api.get('/auth/me'),
  updateProfile: (data) => api.put('/auth/me', data),
}

export const resumeAPI = {
  upload: (formData) => api.post('/resume/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
  getLatest: () => api.get('/resume/latest'),
}

export const agentsAPI = {
  runAgent: (agentType, payload = {}) => api.post('/agents/run', { agent_type: agentType, payload }),
  getRuns: () => api.get('/agents/runs'),
  getLatestRoadmap: () => api.get('/agents/roadmap/latest'),
  getLatestSchedule: () => api.get('/agents/schedule/latest'),
  runPipeline: (targetRole = '', weeks = 12, hoursPerWeek = 10) =>
    api.post('/agents/pipeline', { target_role: targetRole, weeks, hours_per_week: hoursPerWeek }),
  selectRole: (role, allSkills = [], resumeData = null, githubData = null, weeks = 12, hoursPerWeek = 10) =>
    api.post('/agents/select-role', {
      role,
      all_skills: allSkills,
      resume_data: resumeData,
      github_data: githubData,
      weeks,
      hours_per_week: hoursPerWeek,
    }),
}

export const chatAPI = {
  sendMessage: (message) => api.post('/chat/message', { message }),
  getHistory: (limit = 50) => api.get(`/chat/history?limit=${limit}`),
  clearHistory: () => api.delete('/chat/history'),
}

export const dashboardAPI = {
  getData: () => api.get('/dashboard/'),
}

export const exportAPI = {
  downloadCalendar: () => api.get('/export/calendar.ics', { responseType: 'blob' }),
  downloadRoadmapPdf: () => api.get('/export/roadmap/pdf', { responseType: 'blob' }),
}

export default api
