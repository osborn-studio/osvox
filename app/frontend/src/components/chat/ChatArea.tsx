import { useState, useRef, useEffect } from 'react'
import { getHistory, recallMessage, type Message } from '../../api/client'
import styles from './ChatArea.module.css'

interface ChatAreaProps {
  agent: string
  onFileTap: (path: string) => void
}

type HistoryRecord = Partial<Message> & {
  id: string
  created_at: string
  raw_text?: string
  display_text?: string
  polished_text?: string
}

declare global {
  interface Window {
    __voxlog_addMessage?: (msg: Message) => void
  }
}

export function ChatArea({ agent, onFileTap }: ChatAreaProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(true)
  const [currentTime, setCurrentTime] = useState(() => Date.now())
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    getHistory(agent)
      .then(data => {
        // API returns records without role/agent — normalize
        const normalized = (data as HistoryRecord[]).map((m) => ({
          ...m,
          role: m.role || 'me',
          agent: m.agent || agent,
          display_text: m.display_text || m.polished_text || m.raw_text || '',
        }) as Message)
        setMessages(normalized.reverse())
        setLoading(false)
      })
      .catch(() => { setMessages([]); setLoading(false) })
  }, [agent])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length])

  useEffect(() => {
    const interval = window.setInterval(() => setCurrentTime(Date.now()), 30000)
    return () => window.clearInterval(interval)
  }, [])

  // Allow InputBar to push new messages
  useEffect(() => {
    window.__voxlog_addMessage = (msg: Message) => {
      setMessages(prev => [...prev, msg])
    }
  }, [])

  if (loading) return <div className={styles.empty}><span className={styles.emptyHint}>Loading...</span></div>

  if (messages.length === 0) {
    return (
      <div className={styles.empty}>
        <span className={styles.emptyIcon}>🎤</span>
        <p className={styles.emptyTitle}>Your mouth has a save button</p>
        <p className={styles.emptyHint}>Click the mic to start recording</p>
      </div>
    )
  }

  return (
    <div className={styles.chatArea}>
      {messages.map(msg => {
        const text = msg.polished_text || msg.display_text || msg.raw_text
        const isMe = msg.role === 'me'
        const time = msg.created_at?.slice(11, 16) || ''
        const filePaths = (text.match(/[~/][/\w.-]+\.(?:md|pdf|png|jpg|txt)/g) || [])

        return (
          <BubbleRow key={msg.id} isMe={isMe}>
            <Bubble
              text={text}
              isMe={isMe}
              time={time}
              latency={msg.latency_ms}
              filePaths={filePaths}
              onFileTap={onFileTap}
              onRecall={() => recallMessage(msg.id).then(ok => {
                if (ok) setMessages(prev => prev.filter(m => m.id !== msg.id))
              })}
              canRecall={currentTime - new Date(msg.created_at).getTime() < 120000}
              messageId={msg.id}
            />
          </BubbleRow>
        )
      })}
      <div ref={bottomRef} />
    </div>
  )
}

function BubbleRow({ isMe, children }: { isMe: boolean; children: React.ReactNode }) {
  return (
    <div className={`${styles.bubbleRow} ${isMe ? styles.me : styles.other}`}>
      {isMe && <div className={styles.spacer} />}
      {children}
      {!isMe && <div className={styles.spacer} />}
    </div>
  )
}

function Bubble({ text, isMe, time, latency, filePaths, onFileTap, onRecall, canRecall, messageId }: {
  text: string; isMe: boolean; time: string; latency: number
  filePaths: string[]; onFileTap: (p: string) => void
  onRecall: () => void; canRecall: boolean; messageId: string
}) {
  const [hovered, setHovered] = useState(false)
  const [copied, setCopied] = useState(false)

  return (
    <div className={styles.bubbleWrap} onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}>
      <div className={`${styles.bubble} ${isMe ? styles.bubbleMe : styles.bubbleOther}`}>
        <p className={styles.text}>{text}</p>
        {filePaths.map(p => (
          <button key={p} className={styles.fileLink} onClick={() => onFileTap(p)}>📄 {p.split('/').pop()}</button>
        ))}
        {hovered && (
          <div className={styles.actions}>
            <button className={styles.actionBtn} onClick={() => { navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 1500) }}>
              {copied ? '✓' : '📋'}
            </button>
            {canRecall && <button className={styles.actionBtn} onClick={onRecall} style={{color:"var(--red)"}}>↩</button>}
              <button className={styles.actionBtn} onClick={() => { const title = prompt("Task title:"); if (title) { import("../../api/client").then(c => c.createTask(title, "", messageId)) } }} title="Create Task">📋</button>
          </div>
        )}
      </div>
      <div className={styles.meta}>
        {!isMe && <span>👤</span>}
        <span>{time}</span>
        {latency > 0 && <span>· {latency}ms</span>}
        {isMe && <span>🎤</span>}
      </div>
    </div>
  )
}
