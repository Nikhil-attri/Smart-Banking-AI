import { useEffect, useRef, useState } from 'react'
import { getToken } from '../api/client'

const WS_BASE = (import.meta.env.VITE_API_URL || '').replace(/^http/, 'ws')

export function useEmployeeAlerts(enabled: boolean) {
  const [lastAlert, setLastAlert] = useState<Record<string, unknown> | null>(null)
  const [connected, setConnected] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!enabled) return
    const token = getToken()
    if (!token) return

    const url = `${WS_BASE}/ws/employee/alerts?token=${encodeURIComponent(token)}`
    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onopen = () => {
      setConnected(true)
      ws.send('ping')
    }
    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        if (data.type !== 'pong' && data.type !== 'connected') setLastAlert(data)
      } catch { /* ignore */ }
    }
    ws.onclose = () => setConnected(false)

    return () => ws.close()
  }, [enabled])

  return { lastAlert, connected }
}
