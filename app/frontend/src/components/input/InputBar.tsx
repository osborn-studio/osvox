import { useState, useCallback } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { saveText, switchASR, type Message } from '../../api/client'
import styles from './InputBar.module.css'

interface InputBarProps {
  agent: string
}

type VoiceApiResult = Partial<Message> & {
  raw_text?: string
  polished_text?: string
  asr_provider?: string
  latency_ms?: number
}

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err)
}

export function InputBar({ agent }: InputBarProps) {
  const [text, setText] = useState('')
  const [isRecording, setIsRecording] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState('')
  const [currentASR, setCurrentASR] = useState('Auto')
  const [showASRMenu, setShowASRMenu] = useState(false)

  const addMessage = useCallback((msg: VoiceApiResult) => {
    const fn = window.__voxlog_addMessage
    if (fn) fn({
      ...msg,
      id: msg.id || crypto.randomUUID(),
      created_at: msg.created_at || new Date().toISOString(),
      raw_text: msg.raw_text || '',
      polished_text: msg.polished_text || '',
      stt_provider: msg.stt_provider || msg.asr_provider || '',
      latency_ms: msg.latency_ms || 0,
      target_app: msg.target_app || '',
      agent: msg.agent || agent,
      role: msg.role || 'me',
      display_text: msg.display_text || msg.polished_text || msg.raw_text || '',
    })
  }, [agent])

  const startRecording = useCallback(async () => {
    setError('')
    try {
      await invoke('start_recording')
      setIsRecording(true)
    } catch (err: unknown) {
      setError(`Record error: ${err}`)
    }
  }, [])

  const stopAndTranscribe = useCallback(async () => {
    setIsRecording(false)
    setIsProcessing(true)
    setError('')

    try {
      // Stop recording — returns WAV path
      const wavPath = await invoke<string>('stop_recording')

      // Send to API via Rust (bypasses webview restrictions)
      const resultJson = await invoke<string>('send_recording_to_api', {
        wavPath,
        agent,
      })

      let result: VoiceApiResult
      try {
        result = JSON.parse(resultJson)
      } catch {
        setError(`API returned invalid JSON: ${resultJson.substring(0, 100)}`)
        return
      }

      // Check if ASR actually produced text
      const text = result.polished_text || result.raw_text || ''
      if (!text.trim()) {
        setError(`ASR returned empty text (provider: ${result.asr_provider || 'unknown'}, latency: ${result.latency_ms || 0}ms). Try speaking louder or switching ASR model.`)
      }

      addMessage(result)
    } catch (err: unknown) {
      setError(`Error: ${err}`)
    }

    setIsProcessing(false)
  }, [agent, addMessage])

  const cancelRecording = useCallback(async () => {
    setIsRecording(false)
    await invoke('stop_recording').catch(() => undefined)
  }, [])

  const handleSend = async () => {
    if (!text.trim()) return
    const t = text
    setText('')
    setError('')
    try {
      const result = await saveText(t, agent)
      addMessage(result)
    } catch (err: unknown) {
      setError(`Send failed: ${errorMessage(err)}`)
    }
  }

  const handleASRSwitch = async (model: string, label: string) => {
    setCurrentASR(label)
    setShowASRMenu(false)
    await switchASR(model).catch(() => {})
  }

  if (isRecording) {
    return (
      <div className={styles.recordingBar}>
        <button className={styles.cancelBtn} onClick={cancelRecording}>✕</button>
        <div className={styles.listening}>
          <span className={styles.pulse} />
          <span>Listening...</span>
        </div>
        <button className={styles.sendBtn} onClick={stopAndTranscribe}>↑</button>
      </div>
    )
  }

  if (isProcessing) {
    return (
      <div className={styles.processingBar}>
        <span className={styles.spinner}>⟳</span>
        <span>Transcribing...</span>
      </div>
    )
  }

  return (
    <div className={styles.inputBar}>
      {error && <div className={styles.error}>{error}</div>}
      <div className={styles.inputRow}>
        <button className={styles.addBtn} title="Add files">⊕</button>

        <textarea
          className={styles.textInput}
          value={text}
          onChange={e => setText(e.target.value)}
          placeholder="Paste AI response..."
          rows={1}
          onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() } }}
        />

        <div className={styles.asrWrap}>
          <button className={styles.modelBtn} onClick={() => setShowASRMenu(!showASRMenu)}>
            {currentASR}
          </button>
          {showASRMenu && (
            <div className={styles.asrMenu}>
              <div className={styles.asrItem} onClick={() => handleASRSwitch('auto', 'Auto')}>🔄 Auto</div>
              <div className={styles.asrSep} />
              <div className={styles.asrItem} onClick={() => handleASRSwitch('qwen-us', 'Qwen US')}>🇺🇸 Qwen US</div>
              <div className={styles.asrItem} onClick={() => handleASRSwitch('qwen-cn', 'Qwen CN')}>🇨🇳 Qwen CN</div>
              <div className={styles.asrItem} onClick={() => handleASRSwitch('openai', 'Whisper')}>🌐 Whisper</div>
              <div className={styles.asrItem} onClick={() => handleASRSwitch('siliconflow', 'SenseVoice')}>🇨🇳 SenseVoice</div>
              <div className={styles.asrSep} />
              <div className={styles.asrItem} onClick={() => handleASRSwitch('local-qwen', 'Qwen 本地')}>🧠 Qwen 0.6B 本地</div>
              <div className={styles.asrItem} onClick={() => handleASRSwitch('local', 'whisper.cpp')}>💻 whisper.cpp</div>
            </div>
          )}
        </div>

        {text.trim() ? (
          <button className={styles.sendBtn} onClick={handleSend} title="Send">↑</button>
        ) : (
          <button className={styles.micBtn} onClick={startRecording} title="Record voice">🎤</button>
        )}
      </div>
    </div>
  )
}
