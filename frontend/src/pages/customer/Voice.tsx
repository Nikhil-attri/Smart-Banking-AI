import { useState } from 'react'
import { api } from '../../api/client'

export default function CustomerVoice() {
  const [text, setText] = useState('What is my balance?')
  const [response, setResponse] = useState('')
  const [listening, setListening] = useState(false)

  const speak = async () => {
    const res = await api<{ text: string }>('/api/customer/voice', {
      method: 'POST',
      body: JSON.stringify({ text, language: 'en', action: 'synthesize' }),
    })
    setResponse(res.text)
    if ('speechSynthesis' in window) {
      const u = new SpeechSynthesisUtterance(res.text)
      speechSynthesis.speak(u)
    }
  }

  const transcribe = async () => {
    setListening(true)
    const res = await api<{ transcript: string; response: string }>('/api/customer/voice', {
      method: 'POST',
      body: JSON.stringify({ text, language: 'en', action: 'transcribe' }),
    })
    setResponse(res.response)
    setListening(false)
  }

  return (
    <>
      <h2>Voice Banking</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>Speech-to-text · Text-to-speech · Regional languages</p>
      <div className="card">
        <label>Voice command (simulated STT)</label>
        <input value={text} onChange={(e) => setText(e.target.value)} />
        <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem' }}>
          <button type="button" className="btn btn-primary" onClick={transcribe} disabled={listening}>
            {listening ? 'Processing...' : 'Process command'}
          </button>
          <button type="button" className="btn btn-ghost" onClick={speak}>Speak response</button>
        </div>
        {response && (
          <div className="card" style={{ marginTop: '1rem', background: 'var(--surface2)' }}>
            <strong>Assistant:</strong>
            <p style={{ marginTop: '0.5rem', whiteSpace: 'pre-wrap' }}>{response}</p>
          </div>
        )}
      </div>
    </>
  )
}
