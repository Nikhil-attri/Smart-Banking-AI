import { useRef, useEffect, useState } from 'react'
import { useChatWebSocket } from '../../hooks/useChatWebSocket'
import ChatMessage from '../../components/ChatMessage'
import { api, getToken } from '../../api/client'

export default function CustomerChat() {
  const [lang, setLang] = useState('en')
  const [input, setInput] = useState('')
  const { messages, send, connected, typing, sessionId } = useChatWebSocket(lang)
  const bottom = useRef<HTMLDivElement>(null)
  const [historyLoaded, setHistoryLoaded] = useState(false)

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, typing])

  useEffect(() => {
    if (!getToken() || historyLoaded) return
    api<{ session_id: number | null; messages: { role: string; content: string; intent?: string; meta?: { suggestions?: string[]; cards?: unknown[] } }[] }>(
      '/api/chat/history',
    )
      .then((h) => {
        if (h.messages?.length > 1) {
          // WebSocket sends welcome; skip duplicate if history exists
        }
        setHistoryLoaded(true)
      })
      .catch(() => setHistoryLoaded(true))
  }, [historyLoaded])

  const handleSend = () => {
    if (!input.trim()) return
    if (!connected) return
    if (send(input)) setInput('')
  }

  const handleSuggestion = (s: string) => {
    setInput(s)
    if (connected) {
      send(s)
      setInput('')
    }
  }

  return (
    <>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '0.5rem' }}>
        <div>
          <h2 style={{ margin: 0 }}>Aria — Real-time Banking AI</h2>
          <p style={{ color: 'var(--muted)', margin: '0.25rem 0 0', fontSize: '0.9rem' }}>
            Live answers from your account · Products · Fraud help · {connected ? '🟢 Connected' : '🔴 Reconnecting…'}
          </p>
        </div>
        <select value={lang} onChange={(e) => setLang(e.target.value)} style={{ maxWidth: 140 }}>
          <option value="en">English</option>
          <option value="hi">Hindi</option>
          <option value="ta">Tamil</option>
          <option value="te">Telugu</option>
        </select>
      </div>

      <div className="card chat-window chat-window-live">
        <div className="chat-messages chat-messages-live">
          {messages.map((m) => (
            <ChatMessage key={m.id} msg={m} onSuggestion={handleSuggestion} />
          ))}
          {typing && (
            <div className="chat-bubble assistant">
              <div className="chat-avatar">Aria</div>
              <div className="chat-typing">
                <span /><span /><span />
              </div>
            </div>
          )}
          <div ref={bottom} />
        </div>
        <div className="chat-input-row">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
            placeholder="Ask about balance, loans, FD rates, block card…"
            disabled={!connected}
          />
          <button type="button" className="btn btn-primary" onClick={handleSend} disabled={!connected || typing}>
            Send
          </button>
        </div>
      </div>

      {sessionId && (
        <p style={{ fontSize: '0.75rem', color: 'var(--muted)', marginTop: '0.5rem' }}>
          Session #{sessionId} · Messages saved for context
        </p>
      )}
    </>
  )
}
