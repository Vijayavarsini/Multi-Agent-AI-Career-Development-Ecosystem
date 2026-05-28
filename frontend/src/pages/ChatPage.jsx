import React, { useEffect, useRef, useState } from 'react'
import { MessageSquare, Send, Trash2, Loader2, Bot, User, Sparkles } from 'lucide-react'
import useAppStore from '../store/appStore'
import ReactMarkdown from 'react-markdown'
import toast from 'react-hot-toast'

const SUGGESTED_PROMPTS = [
  "What skills should I focus on next?",
  "How do I prepare for a technical interview?",
  "What projects can I build to improve my portfolio?",
  "What's the job market like for my target role?",
  "How long will it take me to be job-ready?",
  "What certifications are worth getting?",
]

const agentTypeColors = {
  profiler: 'text-brand-400',
  market_scout: 'text-accent-cyan',
  strategist: 'text-accent-green',
  scheduler: 'text-accent-yellow',
  general: 'text-gray-400',
}

const agentTypeLabels = {
  profiler: 'Profiler',
  market_scout: 'Market Scout',
  strategist: 'Strategist',
  scheduler: 'Scheduler',
  general: 'Career Coach',
}

function Message({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      {/* Avatar */}
      <div className={`w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 ${
        isUser ? 'bg-brand-600/30' : 'bg-dark-500'
      }`}>
        {isUser ? (
          <User size={14} className="text-brand-400" />
        ) : (
          <Bot size={14} className="text-gray-400" />
        )}
      </div>

      {/* Bubble */}
      <div className={`max-w-[75%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        {!isUser && msg.agent_type && (
          <span className={`text-xs ${agentTypeColors[msg.agent_type] || 'text-gray-500'} font-medium`}>
            {agentTypeLabels[msg.agent_type] || 'AI'} Agent
          </span>
        )}
        <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
          isUser
            ? 'bg-brand-600 text-white rounded-tr-sm'
            : 'bg-dark-600 border border-dark-400 text-gray-200 rounded-tl-sm'
        }`}>
          {isUser ? (
            <p>{msg.content}</p>
          ) : (
            <ReactMarkdown
              components={{
                p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
                strong: ({ children }) => <strong className="text-white font-semibold">{children}</strong>,
                ul: ({ children }) => <ul className="list-disc list-inside space-y-1 my-2">{children}</ul>,
                li: ({ children }) => <li className="text-gray-300">{children}</li>,
                code: ({ children }) => (
                  <code className="bg-dark-800 text-accent-cyan px-1.5 py-0.5 rounded text-xs font-mono">
                    {children}
                  </code>
                ),
              }}
            >
              {msg.content}
            </ReactMarkdown>
          )}
        </div>
        <span className="text-xs text-gray-600">
          {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </span>
      </div>
    </div>
  )
}

export default function ChatPage() {
  const { chatMessages, chatLoading, fetchChatHistory, sendChatMessage, clearChat } = useAppStore()
  const [input, setInput] = useState('')
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    fetchChatHistory()
  }, [])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chatMessages, chatLoading])

  const handleSend = async () => {
    const trimmed = input.trim()
    if (!trimmed || chatLoading) return
    setInput('')
    await sendChatMessage(trimmed)
    inputRef.current?.focus()
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleClear = async () => {
    await clearChat()
    toast.success('Chat cleared')
  }

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)]">
      {/* Header */}
      <div className="flex items-center justify-between mb-4 flex-shrink-0">
        <div>
          <h1 className="font-display text-2xl font-bold text-white flex items-center gap-2">
            <MessageSquare size={24} className="text-brand-400" />
            Career Chat
          </h1>
          <p className="text-gray-400 mt-1">Ask anything about your career, skills, or job market</p>
        </div>
        {chatMessages.length > 0 && (
          <button onClick={handleClear} className="btn-ghost flex items-center gap-2 text-gray-500 hover:text-red-400">
            <Trash2 size={14} />
            Clear
          </button>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-1 mb-4">
        {chatMessages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-16 h-16 rounded-2xl bg-brand-600/15 flex items-center justify-center mb-4">
              <Sparkles size={28} className="text-brand-400" />
            </div>
            <h3 className="font-display text-lg font-semibold text-white mb-2">
              Your AI Career Coach
            </h3>
            <p className="text-gray-400 text-sm max-w-sm mb-6">
              I have full context of your resume, skills, and career goals. Ask me anything!
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-w-lg w-full">
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => setInput(prompt)}
                  className="text-left text-sm text-gray-400 hover:text-gray-200 bg-dark-700 hover:bg-dark-600 border border-dark-500 hover:border-dark-400 rounded-xl px-3 py-2.5 transition-all"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {chatMessages.map(msg => (
              <Message key={msg.id} msg={msg} />
            ))}
            {chatLoading && (
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-xl bg-dark-500 flex items-center justify-center flex-shrink-0">
                  <Bot size={14} className="text-gray-400" />
                </div>
                <div className="bg-dark-600 border border-dark-400 rounded-2xl rounded-tl-sm px-4 py-3">
                  <div className="flex items-center gap-1">
                    {[0, 150, 300].map(delay => (
                      <div
                        key={delay}
                        className="w-2 h-2 bg-brand-400 rounded-full animate-bounce"
                        style={{ animationDelay: `${delay}ms` }}
                      />
                    ))}
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Input */}
      <div className="flex-shrink-0 flex items-end gap-3">
        <textarea
          ref={inputRef}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask your AI career coach anything..."
          rows={1}
          className="input flex-1 resize-none max-h-32 py-3.5"
          style={{ minHeight: '52px' }}
          disabled={chatLoading}
        />
        <button
          onClick={handleSend}
          disabled={!input.trim() || chatLoading}
          className="btn-primary h-[52px] w-[52px] flex items-center justify-center flex-shrink-0"
        >
          {chatLoading ? (
            <Loader2 size={18} className="animate-spin" />
          ) : (
            <Send size={18} />
          )}
        </button>
      </div>
    </div>
  )
}
