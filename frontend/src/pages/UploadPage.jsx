import React, { useCallback, useState, useEffect } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, CheckCircle2, AlertCircle, Loader2, X, Github } from 'lucide-react'
import useAppStore from '../store/appStore'
import useAuthStore from '../store/authStore'
import { resumeAPI } from '../services/api'
import toast from 'react-hot-toast'

export default function UploadPage() {
  const { resume, setResume, fetchResume } = useAppStore()
  const { user, updateUser } = useAuthStore()
  const [uploading, setUploading] = useState(false)
  const [githubInput, setGithubInput] = useState(user?.github_username || '')
  const [savingGithub, setSavingGithub] = useState(false)

  useEffect(() => { fetchResume() }, [])

  const onDrop = useCallback(async (acceptedFiles) => {
    const file = acceptedFiles[0]
    if (!file) return

    if (!file.name.endsWith('.pdf')) {
      toast.error('Only PDF files are accepted')
      return
    }

    setUploading(true)
    const formData = new FormData()
    formData.append('file', file)

    try {
      const { data } = await resumeAPI.upload(formData)
      setResume(data)
      toast.success(`Resume uploaded! Found ${data.skills.length} skills.`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 1,
    disabled: uploading,
  })

  const saveGithub = async () => {
    setSavingGithub(true)
    const result = await updateUser({ github_username: githubInput })
    setSavingGithub(false)
    if (result.success) {
      toast.success('GitHub username saved!')
    } else {
      toast.error('Failed to save')
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Upload Resume</h1>
        <p className="text-gray-400 mt-1">Upload your PDF resume to start the career analysis</p>
      </div>

      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all duration-200 ${
          isDragActive
            ? 'border-brand-500 bg-brand-600/10'
            : uploading
            ? 'border-dark-400 bg-dark-700 cursor-not-allowed'
            : 'border-dark-400 bg-dark-700 hover:border-brand-600/60 hover:bg-brand-600/5'
        }`}
      >
        <input {...getInputProps()} />
        <div className="flex flex-col items-center gap-4">
          {uploading ? (
            <>
              <Loader2 size={40} className="text-brand-400 animate-spin" />
              <p className="text-gray-300 font-medium">Analyzing resume with AI...</p>
              <p className="text-gray-500 text-sm">This may take 15-30 seconds</p>
            </>
          ) : isDragActive ? (
            <>
              <Upload size={40} className="text-brand-400" />
              <p className="text-brand-300 font-medium">Drop it here!</p>
            </>
          ) : (
            <>
              <div className="w-16 h-16 rounded-2xl bg-brand-600/15 flex items-center justify-center">
                <FileText size={32} className="text-brand-400" />
              </div>
              <div>
                <p className="text-gray-200 font-medium">Drag & drop your resume PDF</p>
                <p className="text-gray-500 text-sm mt-1">or click to browse (max 10MB)</p>
              </div>
            </>
          )}
        </div>
      </div>

      {/* GitHub */}
      <div className="card">
        <h3 className="font-display font-semibold text-white mb-4 flex items-center gap-2">
          <Github size={18} className="text-accent-cyan" />
          GitHub Profile (Optional)
        </h3>
        <p className="text-gray-400 text-sm mb-4">
          Connect your GitHub to enhance skill analysis with your actual code history.
        </p>
        <div className="flex gap-3">
          <input
            className="input flex-1"
            placeholder="your-github-username"
            value={githubInput}
            onChange={e => setGithubInput(e.target.value)}
          />
          <button
            className="btn-primary px-5 flex items-center gap-2"
            onClick={saveGithub}
            disabled={savingGithub}
          >
            {savingGithub ? <Loader2 size={14} className="animate-spin" /> : null}
            Save
          </button>
        </div>
      </div>

      {/* Resume Preview */}
      {resume && (
        <div className="card border-accent-green/20">
          <div className="flex items-center gap-3 mb-5">
            <CheckCircle2 size={20} className="text-accent-green" />
            <div>
              <h3 className="font-display font-semibold text-white">{resume.filename}</h3>
              <p className="text-gray-500 text-sm">Uploaded successfully</p>
            </div>
          </div>

          {resume.summary && (
            <p className="text-gray-300 text-sm leading-relaxed mb-5 bg-dark-600 rounded-xl p-4">
              {resume.summary}
            </p>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Skills */}
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-3">
                Skills ({resume.skills.length})
              </h4>
              <div className="flex flex-wrap gap-1.5">
                {resume.skills.slice(0, 20).map((skill, i) => (
                  <span key={i} className="badge bg-brand-600/15 text-brand-300 border border-brand-600/20">
                    {skill}
                  </span>
                ))}
                {resume.skills.length > 20 && (
                  <span className="badge bg-dark-600 text-gray-400">
                    +{resume.skills.length - 20} more
                  </span>
                )}
              </div>
            </div>

            {/* Experience */}
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-3">
                Experience ({resume.experience.length} roles)
              </h4>
              <div className="space-y-2">
                {resume.experience.slice(0, 3).map((exp, i) => (
                  <div key={i} className="bg-dark-600 rounded-lg p-3">
                    <p className="text-sm font-medium text-gray-200">{exp.title}</p>
                    <p className="text-xs text-gray-500">{exp.company} · {exp.duration}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
