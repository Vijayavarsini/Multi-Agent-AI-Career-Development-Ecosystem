import React, { useState } from 'react'
import { User, Target, Github, Save, Loader2, Shield } from 'lucide-react'
import useAuthStore from '../store/authStore'
import toast from 'react-hot-toast'

export default function ProfilePage() {
  const { user, updateUser } = useAuthStore()
  const [form, setForm] = useState({
    name: user?.name || '',
    github_username: user?.github_username || '',
    career_goal: user?.career_goal || '',
  })
  const [saving, setSaving] = useState(false)

  const handleSave = async () => {
    setSaving(true)
    const result = await updateUser(form)
    setSaving(false)
    if (result.success) {
      toast.success('Profile updated!')
    } else {
      toast.error(result.error || 'Update failed')
    }
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white flex items-center gap-2">
          <User size={24} className="text-brand-400" />
          Profile Settings
        </h1>
        <p className="text-gray-400 mt-1">Manage your account and career preferences</p>
      </div>

      {/* Account info */}
      <div className="card">
        <div className="flex items-center gap-4 mb-6">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-brand-500 to-accent-cyan flex items-center justify-center">
            <span className="font-display text-2xl font-bold text-white">
              {user?.name?.[0]?.toUpperCase()}
            </span>
          </div>
          <div>
            <p className="font-display font-semibold text-white text-lg">{user?.name}</p>
            <p className="text-gray-400">{user?.email}</p>
            <p className="text-gray-600 text-xs mt-1">
              Member since {new Date(user?.created_at).toLocaleDateString()}
            </p>
          </div>
        </div>

        <div className="space-y-4">
          <div>
            <label className="label flex items-center gap-2">
              <User size={14} />
              Full Name
            </label>
            <input
              className="input"
              value={form.name}
              onChange={e => setForm({ ...form, name: e.target.value })}
            />
          </div>

          <div>
            <label className="label flex items-center gap-2">
              <Shield size={14} />
              Email Address
            </label>
            <input
              className="input opacity-60 cursor-not-allowed"
              value={user?.email}
              disabled
            />
            <p className="text-xs text-gray-600 mt-1">Email cannot be changed</p>
          </div>

          <div>
            <label className="label flex items-center gap-2">
              <Github size={14} />
              GitHub Username
            </label>
            <input
              className="input"
              placeholder="your-github-username"
              value={form.github_username}
              onChange={e => setForm({ ...form, github_username: e.target.value })}
            />
            <p className="text-xs text-gray-500 mt-1">
              Used to analyze your repositories and coding activity
            </p>
          </div>

          <div>
            <label className="label flex items-center gap-2">
              <Target size={14} />
              Career Goal / Target Role
            </label>
            <input
              className="input"
              placeholder="e.g. Senior Full-Stack Engineer, ML Engineer, DevOps Lead"
              value={form.career_goal}
              onChange={e => setForm({ ...form, career_goal: e.target.value })}
            />
            <p className="text-xs text-gray-500 mt-1">
              Leave blank to let the AI suggest suitable roles based on your skills
            </p>
          </div>

          <button
            onClick={handleSave}
            disabled={saving}
            className="btn-primary flex items-center gap-2"
          >
            {saving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
            {saving ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </div>

      {/* Career Goal Tips */}
      <div className="card border-accent-cyan/20 bg-accent-cyan/5">
        <h3 className="font-display font-semibold text-white mb-3 flex items-center gap-2">
          <Target size={16} className="text-accent-cyan" />
          How Career Goals Work
        </h3>
        <ul className="space-y-2 text-sm text-gray-400">
          <li className="flex items-start gap-2">
            <span className="text-accent-cyan mt-0.5">→</span>
            <span>If you set a goal, all agents will tailor analysis towards that role</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-accent-cyan mt-0.5">→</span>
            <span>If you leave it blank, the Profiler Agent will suggest 3 roles based on your skills</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-accent-cyan mt-0.5">→</span>
            <span>Be specific: "Senior React Engineer" is better than just "Developer"</span>
          </li>
        </ul>
      </div>
    </div>
  )
}
