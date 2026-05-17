import { useCallback, useEffect, useRef, useState } from 'react'
import { getToken } from '../api/client'

export interface ChatCard {
  type: string
  title?: string
  value?: string
  subtitle?: string
  items?: Record<string, unknown>[]
  grade?: string
  score?: number
}

export interface ChatMsg {
  id: string
  role: 'user' | 'assistant'
  content: string
  streaming?: boolean
  intent?: string
  cards?: ChatCard[]
  suggestions?: string[]
}

function wsBase() {
  if (typeof window === 'undefined') return 'ws://localhost:8000'
  const api = import.meta.env.VITE_API_URL
  if (api) return api.replace(/^http/, 'ws')
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${proto}//${window.location.host}`
}

export function useChatWebSocket(language: string) {
  const [messages, setMessages] = useState<ChatMsg[]>([])
  const [sessionId, setSessionId] = useState<number | null>(null)
  const [connected, setConnected] = useState(false)
  const [typing, setTyping] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  const streamIdRef = useRef<string | null>(null)

  const connect = useCallback(() => {
    const token = getToken()
    if (!token || wsRef.current?.readyState === WebSocket.OPEN) return

    const ws = new WebSocket(`${wsBase()}/api/chat/ws?token=${encodeURIComponent(token)}`)
    wsRef.current = ws

    ws.onopen = () => setConnected(true)
    ws.onclose = () => setConnected(false)
    ws.onmessage = (ev) => {
      const data = JSON.parse(ev.data)
      if (data.type === 'connected') {
        setMessages([{
          id: 'welcome',
          role: 'assistant',
          content: data.message,
          suggestions: [
            'What is my balance?',
            'Show mini statement',
            'Explain home loan rates',
            'Spending insights this month',
          ],
        }])
        return
      }
      if (data.type === 'typing') {
        setTyping(!!data.active)
        return
      }
      if (data.type === 'start') {
        const id = `stream-${Date.now()}`
        streamIdRef.current = id
        if (data.session_id) setSessionId(data.session_id)
        setMessages((m) => [...m, { id, role: 'assistant', content: '', streaming: true, intent: data.intent }])
        return
      }
      if (data.type === 'token' && streamIdRef.current) {
        const sid = streamIdRef.current
        setMessages((m) =>
          m.map((msg) => (msg.id === sid ? { ...msg, content: msg.content + data.content } : msg)),
        )
        return
      }
      if (data.type === 'done') {
        const sid = streamIdRef.current
        streamIdRef.current = null
        if (data.session_id) setSessionId(data.session_id)
        setMessages((m) =>
          m.map((msg) =>
            msg.id === sid
              ? {
                  ...msg,
                  content: data.content,
                  streaming: false,
                  intent: data.intent,
                  cards: data.cards,
                  suggestions: data.suggestions,
                }
              : msg,
          ),
        )
      }
    }
  }, [])

  useEffect(() => {
    connect()
    return () => wsRef.current?.close()
  }, [connect])

  const send = useCallback(
    (text: string) => {
      if (!text.trim() || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return false
      const userMsg: ChatMsg = { id: `u-${Date.now()}`, role: 'user', content: text.trim() }
      setMessages((m) => [...m, userMsg])
      wsRef.current.send(
        JSON.stringify({ message: text.trim(), language, session_id: sessionId }),
      )
      return true
    },
    [language, sessionId],
  )

  return { messages, send, connected, typing, sessionId, setMessages }
}
