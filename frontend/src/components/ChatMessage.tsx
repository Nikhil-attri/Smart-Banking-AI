import type { ChatCard, ChatMsg } from '../hooks/useChatWebSocket'

function renderMarkdown(text: string) {
  const lines = text.split('\n')
  return lines.map((line, i) => {
    const html = line
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/_(.+?)_/g, '<em>$1</em>')
      .replace(/`(.+?)`/g, '<code>$1</code>')
    if (line.startsWith('| ') && line.includes('|')) {
      return <div key={i} className="chat-table-row" dangerouslySetInnerHTML={{ __html: html }} />
    }
    if (line.startsWith('• ')) {
      return <li key={i} dangerouslySetInnerHTML={{ __html: html.slice(2) }} />
    }
    if (!line.trim()) return <br key={i} />
    return <p key={i} dangerouslySetInnerHTML={{ __html: html }} />
  })
}

function CardView({ card }: { card: ChatCard }) {
  if (card.type === 'balance') {
    return (
      <div className="chat-card">
        <div className="chat-card-label">{card.title}</div>
        <div className="chat-card-value">{card.value}</div>
        {card.subtitle && <div className="chat-card-sub">{card.subtitle}</div>}
      </div>
    )
  }
  if (card.type === 'transactions' && card.items) {
    return (
      <div className="chat-card">
        <div className="chat-card-label">{card.title}</div>
        {card.items.map((t, i) => (
          <div key={i} className="chat-card-row">
            {String(t.date)} · {t.type === 'credit' ? '+' : '−'}₹{Number(t.amount).toLocaleString()} · {String(t.merchant || '')}
          </div>
        ))}
      </div>
    )
  }
  if (card.type === 'health') {
    return (
      <div className="chat-card">
        <div className="chat-card-label">{card.title}</div>
        <div className="chat-card-value">{card.grade} — {card.score}/100</div>
      </div>
    )
  }
  return null
}

export default function ChatMessage({
  msg,
  onSuggestion,
}: {
  msg: ChatMsg
  onSuggestion: (s: string) => void
}) {
  return (
    <div className={`chat-bubble ${msg.role}`}>
      {msg.role === 'assistant' && <div className="chat-avatar">Aria</div>}
      <div className="chat-bubble-body">
        <div className="chat-content">{renderMarkdown(msg.content)}</div>
        {msg.streaming && <span className="chat-cursor">▋</span>}
        {msg.cards?.map((c, i) => <CardView key={i} card={c} />)}
        {msg.intent && !msg.streaming && <span className="chat-intent-badge">{msg.intent}</span>}
        {msg.suggestions && msg.suggestions.length > 0 && !msg.streaming && (
          <div className="chat-suggestions">
            {msg.suggestions.map((s) => (
              <button key={s} type="button" className="chat-chip" onClick={() => onSuggestion(s)}>
                {s}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
