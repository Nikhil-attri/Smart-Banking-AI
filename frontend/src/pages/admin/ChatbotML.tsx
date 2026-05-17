import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function AdminChatbotML() {
  const [status, setStatus] = useState<Record<string, unknown> | null>(null)
  const [samples, setSamples] = useState<{ id: number; text: string; intent: string }[]>([])
  const [text, setText] = useState('')
  const [intent, setIntent] = useState('balance')
  const [trainResult, setTrainResult] = useState<string | null>(null)
  const [predictText, setPredictText] = useState('What is my balance?')
  const [predictOut, setPredictOut] = useState<Record<string, unknown> | null>(null)
  const [loading, setLoading] = useState(false)

  const load = () => {
    api<Record<string, unknown>>('/api/ml/chatbot/status').then(setStatus)
    api<{ samples: { id: number; text: string; intent: string }[] }>('/api/ml/chatbot/dataset?limit=30').then((d) =>
      setSamples(d.samples),
    )
  }

  useEffect(() => { load() }, [])

  const seed = async () => {
    setLoading(true)
    try {
      await api('/api/ml/chatbot/dataset/seed-default', { method: 'POST' })
      load()
    } finally {
      setLoading(false)
    }
  }

  const train = async () => {
    setLoading(true)
    setTrainResult(null)
    try {
      const r = await api<{ accuracy: number; f1_macro: number; intents: string[] }>('/api/ml/chatbot/train', {
        method: 'POST',
      })
      setTrainResult(`Trained! Accuracy ${(r.accuracy * 100).toFixed(1)}% · F1 ${(r.f1_macro * 100).toFixed(1)}% · ${r.intents.length} intents`)
      load()
    } catch (e) {
      setTrainResult(e instanceof Error ? e.message : 'Training failed')
    } finally {
      setLoading(false)
    }
  }

  const addSample = async () => {
    if (!text.trim()) return
    await api('/api/ml/chatbot/dataset', {
      method: 'POST',
      body: JSON.stringify({ samples: [{ text, intent }] }),
    })
    setText('')
    load()
  }

  const testPredict = async () => {
    const r = await api<Record<string, unknown>>('/api/ml/chatbot/predict', {
      method: 'POST',
      body: JSON.stringify({ text: predictText }),
    })
    setPredictOut(r)
  }

  const onFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const form = new FormData()
    form.append('file', file)
    const token = localStorage.getItem('token')
    const base = import.meta.env.VITE_API_URL || ''
    await fetch(`${base}/api/ml/chatbot/dataset/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    })
    load()
  }

  return (
    <>
      <h2>Chatbot ML Training</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>
        Train TF-IDF + Logistic Regression on your own phrases. Model overrides rules when confident.
      </p>

      <div className="grid grid-3">
        <div className="card">
          <div className="stat-label">Model status</div>
          <div className="stat-value" style={{ fontSize: '1.1rem' }}>
            {status?.trained ? 'Trained' : 'Not trained'}
          </div>
          {status?.trained && (
            <p style={{ fontSize: '0.85rem', marginTop: '0.5rem', color: 'var(--muted)' }}>
              Accuracy: {String(status.accuracy)} · Intents: {String((status.intents as string[])?.length)}
            </p>
          )}
        </div>
        <div className="card">
          <button type="button" className="btn btn-ghost" style={{ width: '100%', marginBottom: '0.5rem' }} onClick={seed} disabled={loading}>
            Load default dataset
          </button>
          <button type="button" className="btn btn-primary" style={{ width: '100%' }} onClick={train} disabled={loading}>
            Train model
          </button>
          {trainResult && <p style={{ marginTop: '0.75rem', fontSize: '0.85rem' }}>{trainResult}</p>}
        </div>
        <div className="card">
          <label>Upload CSV</label>
          <input type="file" accept=".csv,.jsonl" onChange={onFile} />
          <p style={{ fontSize: '0.75rem', color: 'var(--muted)', marginTop: '0.5rem' }}>Columns: text, intent, response (optional)</p>
        </div>
      </div>

      <div className="grid grid-2" style={{ marginTop: '1rem' }}>
        <div className="card">
          <h3>Add training example</h3>
          <label>User message</label>
          <input value={text} onChange={(e) => setText(e.target.value)} placeholder="e.g. Show my savings balance" />
          <label>Intent</label>
          <input value={intent} onChange={(e) => setIntent(e.target.value)} placeholder="balance" />
          <button type="button" className="btn btn-primary" onClick={addSample}>Add to dataset</button>
          <h4 style={{ marginTop: '1.25rem' }}>Recent samples</h4>
          {samples.slice(0, 8).map((s) => (
            <p key={s.id} style={{ fontSize: '0.8rem', marginTop: '0.35rem' }}>
              <span className="badge badge-success">{s.intent}</span> {s.text}
            </p>
          ))}
        </div>
        <div className="card">
          <h3>Test prediction</h3>
          <input value={predictText} onChange={(e) => setPredictText(e.target.value)} />
          <button type="button" className="btn btn-ghost" style={{ marginTop: '0.5rem' }} onClick={testPredict}>
            Predict
          </button>
          {predictOut && (
            <pre style={{ marginTop: '1rem', fontSize: '0.8rem', overflow: 'auto', background: 'var(--bg)', padding: '0.75rem', borderRadius: 8 }}>
              {JSON.stringify(predictOut, null, 2)}
            </pre>
          )}
        </div>
      </div>
    </>
  )
}
