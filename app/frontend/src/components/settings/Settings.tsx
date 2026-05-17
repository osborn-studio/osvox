import { useState, useEffect, useCallback } from 'react'
import {
  getDictionary, addDictTerm, deleteDictTerm,
  getLocalModelStatus, triggerModelDownload,
  getAllAgents, createAgent, deleteAgent,
  type AgentFull, type ModelStatus,
} from '../../api/client'
import styles from './Settings.module.css'

const BASE = 'http://127.0.0.1:7890'
const TOKEN = 'voxlog-dev-token'
const authHeaders = () => ({ 'Authorization': `Bearer ${TOKEN}`, 'Content-Type': 'application/json' })

type Tab = 'general' | 'vocabulary' | 'agents' | 'modes' | 'history' | 'about'

interface GeneralSettings {
  asr_provider?: string
  mode?: string
}

interface DictionaryData {
  corrections?: Record<string, string>
  preserve?: string[]
}

interface HistoryStats {
  total_recordings?: number
  total_duration_min?: number
  today_recordings?: number
  avg_latency_ms?: number
}

interface HistoryRecord {
  id: string
  created_at?: string
  duration_seconds?: number
  asr_provider?: string
  latency_ms?: number
  agent?: string
  polished?: boolean
  polished_text?: string
  raw_text?: string
}

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err)
}

const TABS: { id: Tab; name: string; sub: string }[] = [
  { id: 'general',    name: '通用',   sub: '接口配置与系统权限' },
  { id: 'vocabulary',  name: '词汇',   sub: '热词与片段替换' },
  { id: 'agents',      name: '特工',   sub: 'Agent 管理' },
  { id: 'modes',       name: '模式',   sub: '处理与默认行为' },
  { id: 'history',     name: '历史',   sub: '会话与日志保留' },
  { id: 'about',       name: '关于',   sub: '版本、许可证与支持' },
]

interface SettingsProps { onClose: () => void }

export function Settings({ onClose }: SettingsProps) {
  const [tab, setTab] = useState<Tab>('general')
  return (
    <div className={styles.overlay} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className={styles.window}>
        <div className={styles.nav}>
          <div className={styles.brand}>
            <div className={styles.brandLabel}>VOXLOG</div>
            <div className={styles.brandTitle}>偏好设置</div>
          </div>
          {TABS.map(t => (
            <div key={t.id} className={tab === t.id ? styles.navItemActive : styles.navItem} onClick={() => setTab(t.id)}>
              <span className={styles.navName}>{t.name}</span>
              <span className={styles.navSub}>{t.sub}</span>
            </div>
          ))}
        </div>
        <div className={styles.content}>
          {tab === 'general' && <GeneralTab />}
          {tab === 'vocabulary' && <VocabularyTab />}
          {tab === 'agents' && <AgentsTab />}
          {tab === 'modes' && <ModesTab />}
          {tab === 'history' && <HistoryTab />}
          {tab === 'about' && <AboutTab />}
        </div>
      </div>
    </div>
  )
}

// ─── General Tab ───

const ASR_PROVIDERS = [
  { id: 'local-qwen', name: 'Qwen 0.6B 本地', desc: 'MLX 4-bit, 离线' },
  { id: 'auto',       name: 'Auto',           desc: '根据网络自动选择' },
  { id: 'qwen-us',    name: 'Qwen US',        desc: 'DashScope US 云端' },
  { id: 'qwen-cn',    name: 'Qwen CN',        desc: 'DashScope CN 云端' },
  { id: 'openai',     name: 'OpenAI Whisper',  desc: '云端' },
  { id: 'siliconflow', name: 'SenseVoice',    desc: 'SiliconFlow 云端' },
]

function GeneralTab() {
  const [model, setModel] = useState<ModelStatus | null>(null)
  const [settings, setSettings] = useState<GeneralSettings | null>(null)
  const [asrTest, setAsrTest] = useState<string>('')
  const [llmTest, setLlmTest] = useState<string>('')

  useEffect(() => {
    getLocalModelStatus().then(setModel).catch(() => {})
    fetch(`${BASE}/v1/settings`, { headers: authHeaders() }).then(r => r.json()).then(setSettings).catch(() => {})
    const i = setInterval(() => getLocalModelStatus().then(setModel).catch(() => {}), 5000)
    return () => clearInterval(i)
  }, [])

  const switchASR = async (provider: string) => {
    const r = await fetch(`${BASE}/v1/settings`, { method: 'POST', headers: authHeaders(), body: JSON.stringify({ asr_provider: provider }) })
    setSettings(await r.json())
  }

  const testASR = async () => {
    setAsrTest('测试中...')
    try {
      const r = await fetch(`${BASE}/v1/test-connection`, { method: 'POST', headers: authHeaders(), body: JSON.stringify({ service: 'asr', provider: settings?.asr_provider || 'auto' }) })
      const data = await r.json()
      setAsrTest(data.status === 'ok' ? `✓ ${data.provider} (${data.latency_ms}ms)` : `✗ ${data.error}`)
    } catch (e: unknown) { setAsrTest(`✗ ${errorMessage(e)}`) }
  }

  const testLLM = async () => {
    setLlmTest('测试中...')
    try {
      const r = await fetch(`${BASE}/v1/test-connection`, { method: 'POST', headers: authHeaders(), body: JSON.stringify({ service: 'llm' }) })
      const data = await r.json()
      setLlmTest(data.status === 'ok' ? `✓ ${data.provider}` : `✗ ${data.error}`)
    } catch (e: unknown) { setLlmTest(`✗ ${errorMessage(e)}`) }
  }

  return (
    <>
      <div className={styles.sectionLabel}>GENERAL</div>
      <div className={styles.sectionTitle}>通用设置</div>
      <div className={styles.sectionDesc}>接口配置与系统权限。</div>

      {/* 系统权限 */}
      <div className={styles.card}>
        <div className={styles.cardTitle}>系统权限</div>
        <div style={{ display: 'flex', gap: 10 }}>
          <div className={styles.permBadge}>
            <span className={styles.permIcon}>🎤</span>
            <div>
              <div className={styles.permLabel}>麦克风</div>
              <div className={styles.permStatus} style={{ color: 'var(--green)' }}>✓ 已授权</div>
            </div>
          </div>
          <div className={styles.permBadge}>
            <span className={styles.permIcon}>🧠</span>
            <div>
              <div className={styles.permLabel}>本地 ASR</div>
              <div className={styles.permStatus} style={{ color: model?.status === 'ready' ? 'var(--green)' : 'var(--orange)' }}>
                {model?.status === 'ready' ? '✓ 已就绪 (4-bit)' : model?.status === 'downloading' ? '⬇ 下载中...' : model?.status === 'loading' ? '⏳ 加载中...' : '✗ 未加载'}
              </div>
            </div>
          </div>
        </div>
        {model && model.status !== 'ready' && model.status !== 'downloading' && model.status !== 'loading' && (
          <button className={styles.exportBtn} style={{ marginTop: 8 }} onClick={() => triggerModelDownload()}>下载模型 (~1.8GB)</button>
        )}
      </div>

      {/* ASR 引擎选择 */}
      <div className={styles.card}>
        <div className={styles.cardTitle}>语音识别引擎</div>
        <div className={styles.hint} style={{ marginBottom: 8 }}>选择默认的 ASR 引擎。</div>
        <select
          value={settings?.asr_provider || 'auto'}
          onChange={e => switchASR(e.target.value)}
          style={{ width: '100%', padding: '8px 10px', background: 'var(--bg-hover)', border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)', color: 'var(--text-primary)', fontSize: 13 }}
        >
          {ASR_PROVIDERS.map(p => (
            <option key={p.id} value={p.id}>{p.name} — {p.desc}</option>
          ))}
        </select>
        <div style={{ display: 'flex', gap: 8, marginTop: 8, alignItems: 'center' }}>
          <button className={styles.exportBtn} onClick={testASR}>测试连接</button>
          {asrTest && <span style={{ fontSize: 11, color: asrTest.startsWith('✓') ? 'var(--green)' : asrTest.startsWith('✗') ? 'var(--red)' : 'var(--text-muted)' }}>{asrTest}</span>}
        </div>
      </div>

      {/* LLM 引擎 */}
      <div className={styles.card}>
        <div className={styles.cardTitle}>LLM 文本处理</div>
        <div className={styles.row}>
          <span className={styles.rowLabel}>服务商</span>
          <span className={styles.rowValue}>OpenAI</span>
        </div>
        <div className={styles.row}>
          <span className={styles.rowLabel}>模型</span>
          <span className={styles.rowValue}>GPT-4o-mini</span>
        </div>
        <div className={styles.row}>
          <span className={styles.rowLabel}>后端</span>
          <span className={styles.rowValue}>http://127.0.0.1:7890</span>
        </div>
        <div style={{ display: 'flex', gap: 8, marginTop: 4, alignItems: 'center' }}>
          <button className={styles.exportBtn} onClick={testLLM}>测试连接</button>
          {llmTest && <span style={{ fontSize: 11, color: llmTest.startsWith('✓') ? 'var(--green)' : llmTest.startsWith('✗') ? 'var(--red)' : 'var(--text-muted)' }}>{llmTest}</span>}
        </div>
      </div>
    </>
  )
}

// ─── Vocabulary Tab ───

function VocabularyTab() {
  const [corrections, setCorrections] = useState<Record<string, string>>({})
  const [preserve, setPreserve] = useState<string[]>([])
  const [newHotword, setNewHotword] = useState('')
  const [newTrigger, setNewTrigger] = useState('')
  const [newValue, setNewValue] = useState('')
  const [status, setStatus] = useState('')

  const load = useCallback(() => {
    getDictionary().then((d: DictionaryData) => {
      setCorrections(d.corrections || {})
      setPreserve(d.preserve || [])
    }).catch(() => {})
  }, [])

  useEffect(() => { load() }, [load])

  const addHotword = async () => {
    const w = newHotword.trim()
    if (!w) return
    if (preserve.includes(w)) { setStatus(`"${w}" 已存在`); return }
    try {
      await addDictTerm(w.toLowerCase(), w)
      setNewHotword('')
      setStatus(`已添加 "${w}"`)
      load()
    } catch (e: unknown) { setStatus(`添加失败: ${errorMessage(e)}`) }
  }

  const removeHotword = async (word: string) => {
    // Find all triggers that map to this word
    const triggers = Object.entries(corrections).filter(([, v]) => v === word).map(([k]) => k)
    for (const t of triggers) {
      await deleteDictTerm(t).catch(() => {})
    }
    setStatus(`已移除 "${word}"`)
    load()
  }

  const addSnippet = async () => {
    const t = newTrigger.trim()
    const v = newValue.trim()
    if (!t || !v) return
    if (corrections[t]) { setStatus(`触发词 "${t}" 已存在`); return }
    try {
      await addDictTerm(t, v)
      setNewTrigger('')
      setNewValue('')
      setStatus(`已添加 "${t}" → "${v}"`)
      load()
    } catch (e: unknown) { setStatus(`添加失败: ${errorMessage(e)}`) }
  }

  const removeSnippet = async (trigger: string) => {
    try {
      await deleteDictTerm(trigger)
      setStatus(`已移除 "${trigger}"`)
      load()
    } catch (e: unknown) { setStatus(`删除失败: ${errorMessage(e)}`) }
  }

  return (
    <>
      <div className={styles.sectionLabel}>VOCABULARY</div>
      <div className={styles.sectionTitle}>词汇管理</div>
      <div className={styles.sectionDesc}>热词提升识别准确率，片段替换实现语音快捷纠错。词典在 ASR 转写后、LLM 润色前自动应用。</div>

      {status && <div style={{ fontSize: 11, color: 'var(--green)', marginBottom: 8 }}>{status}</div>}

      {/* ASR 热词 */}
      <div className={styles.card}>
        <div className={styles.cardTitle}>ASR 热词 ({preserve.length})</div>
        <div className={styles.hint} style={{ marginBottom: 8 }}>添加容易被误识别的专有名词。这些词会在词典纠正中被保留原样。</div>
        <div className={styles.tagWrap}>
          {preserve.map(w => (
            <div key={w} className={styles.tag}>
              <span>{w}</span>
              <span className={styles.tagRemove} onClick={() => removeHotword(w)}>×</span>
            </div>
          ))}
        </div>
        <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
          <input
            className={styles.tagInput}
            value={newHotword}
            onChange={e => setNewHotword(e.target.value)}
            placeholder="添加热词..."
            onKeyDown={e => e.key === 'Enter' && addHotword()}
          />
          <span className={styles.addBtn} onClick={addHotword}>⊕</span>
        </div>
        <div className={styles.hint}>回车或点 ⊕ 添加，点 × 移除</div>
      </div>

      {/* 片段替换 */}
      <div className={styles.card}>
        <div className={styles.cardTitle}>片段替换 ({Object.keys(corrections).length})</div>
        <div className={styles.hint} style={{ marginBottom: 8 }}>语音中说到触发词时，最终输出会自动替换为对应内容。</div>
        <div style={{ maxHeight: 240, overflowY: 'auto' }}>
          {Object.entries(corrections).map(([trigger, value]) => (
            <div key={trigger} className={styles.snippetRow}>
              <span className={styles.snippetTrigger}>{trigger}</span>
              <span className={styles.snippetArrow}>→</span>
              <span className={styles.snippetValue}>{value}</span>
              <span className={`${styles.snippetBtn} ${styles.snippetBtnDanger}`} onClick={() => removeSnippet(trigger)}>×</span>
            </div>
          ))}
        </div>
        <div className={styles.divider} />
        <div className={styles.addRow}>
          <input className={styles.addInput} value={newTrigger} onChange={e => setNewTrigger(e.target.value)} placeholder="触发词" />
          <span className={styles.snippetArrow}>→</span>
          <input className={styles.addInput} value={newValue} onChange={e => setNewValue(e.target.value)} placeholder="替换内容"
            onKeyDown={e => e.key === 'Enter' && addSnippet()} />
          <span className={styles.addBtn} onClick={addSnippet}>⊕</span>
        </div>
        <div className={styles.hint}>示例: "我的邮箱" → "hello@example.com"</div>
      </div>
    </>
  )
}

// ─── Agents Tab ───

function AgentsTab() {
  const [agents, setAgents] = useState<AgentFull[]>([])
  const [newName, setNewName] = useState('')
  const [newEmoji, setNewEmoji] = useState('🤖')

  useEffect(() => { getAllAgents().then(setAgents).catch(() => {}) }, [])

  const handleAdd = async () => {
    if (!newName.trim()) return
    const a = await createAgent(newName, newEmoji || '🤖')
    setAgents(prev => [...prev, a])
    setNewName(''); setNewEmoji('🤖')
  }

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`删除 Agent "${name}"?`)) return
    await deleteAgent(id)
    setAgents(prev => prev.filter(a => a.id !== id))
  }

  const topLevel = agents.filter(a => !a.parent_id)
  const subAgents = (pid: string) => agents.filter(a => a.parent_id === pid)

  return (
    <>
      <div className={styles.sectionLabel}>AGENTS</div>
      <div className={styles.sectionTitle}>特工管理</div>
      <div className={styles.sectionDesc}>管理语音消息的归属 Agent。</div>

      {topLevel.map(agent => (
        <div key={agent.id} className={styles.card}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 20 }}>{agent.emoji}</span>
            <div style={{ flex: 1 }}>
              <div className={styles.cardTitle} style={{ margin: 0 }}>{agent.name}</div>
              <div className={styles.hint}>{agent.agent_type === 'system_default' ? '系统内置' : '自定义'}</div>
            </div>
            {agent.binding_status === 'bound' && <span title="已绑定">🔗</span>}
            {agent.agent_type === 'user_created' && (
              <span className={`${styles.snippetBtn} ${styles.snippetBtnDanger}`} onClick={() => handleDelete(agent.id, agent.name)}>删除</span>
            )}
          </div>
          {subAgents(agent.id).length > 0 && (
            <div style={{ marginTop: 8, paddingLeft: 28 }}>
              {subAgents(agent.id).map(sub => (
                <div key={sub.id} className={styles.row}>
                  <span className={styles.rowLabel}>{sub.emoji} {sub.name}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      ))}

      <div className={styles.card}>
        <div className={styles.cardTitle}>添加 Agent</div>
        <div className={styles.addRow}>
          <input className={styles.addInput} style={{ width: 40, textAlign: 'center' }}
            value={newEmoji} onChange={e => setNewEmoji(e.target.value)} maxLength={2} />
          <input className={styles.addInput} style={{ flex: 1 }}
            value={newName} onChange={e => setNewName(e.target.value)}
            placeholder="Agent 名称" onKeyDown={e => e.key === 'Enter' && handleAdd()} />
          <span className={styles.addBtn} onClick={handleAdd}>⊕</span>
        </div>
      </div>
    </>
  )
}

// ─── Modes Tab ───

function ModesTab() {
  const [mode, setMode] = useState('performance')
  const [status, setStatus] = useState('')

  useEffect(() => {
    fetch(`${BASE}/v1/settings`, { headers: authHeaders() })
      .then(r => r.json()).then(d => setMode(d.mode || 'performance')).catch(() => {})
  }, [])

  const switchMode = async (m: string) => {
    setMode(m)
    await fetch(`${BASE}/v1/settings`, { method: 'POST', headers: authHeaders(), body: JSON.stringify({ mode: m }) })
    setStatus(m === 'fast' ? '已切换到快速模式 (跳过 LLM)' : '已切换到性能模式 (完整流水线)')
    setTimeout(() => setStatus(''), 3000)
  }

  return (
    <>
      <div className={styles.sectionLabel}>MODES</div>
      <div className={styles.sectionTitle}>处理模式</div>
      <div className={styles.sectionDesc}>配置语音转写后的文本处理流水线。快速模式输出原始文本，其他模式经 LLM 加工。</div>

      {status && <div style={{ fontSize: 12, color: 'var(--green)', marginBottom: 12, fontWeight: 500 }}>{status}</div>}

      <div className={styles.card}>
        <div className={styles.cardTitle}>内置模式</div>
        <div style={{ display: 'flex', gap: 12 }}>
          {/* 快速模式 */}
          <div
            onClick={() => switchMode('fast')}
            style={{
              flex: 1, padding: 14, borderRadius: 'var(--radius-md)', cursor: 'pointer',
              border: mode === 'fast' ? '2px solid var(--green)' : '2px solid var(--border)',
              background: mode === 'fast' ? 'rgba(63, 185, 80, 0.1)' : 'var(--bg-hover)',
            }}
          >
            <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 4 }}>⚡ 快速模式</div>
            <div className={styles.hint}>ASR 转写 + 词典纠正 → 立即输出</div>
            <div className={styles.hint}>跳过 LLM 润色，低延迟</div>
            <div className={styles.hint} style={{ color: mode === 'fast' ? 'var(--green)' : 'var(--text-muted)', marginTop: 6, fontWeight: 600 }}>
              {mode === 'fast' ? '● 当前启用' : '○ 点击启用'}
            </div>
          </div>

          {/* 性能模式 */}
          <div
            onClick={() => switchMode('performance')}
            style={{
              flex: 1, padding: 14, borderRadius: 'var(--radius-md)', cursor: 'pointer',
              border: mode === 'performance' ? '2px solid var(--accent)' : '2px solid var(--border)',
              background: mode === 'performance' ? 'rgba(88, 166, 255, 0.1)' : 'var(--bg-hover)',
            }}
          >
            <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 4 }}>🔋 性能模式</div>
            <div className={styles.hint}>ASR 转写 + 词典纠正 + LLM 润色</div>
            <div className={styles.hint}>去口头禅、修标点、全角处理</div>
            <div className={styles.hint} style={{ color: mode === 'performance' ? 'var(--accent)' : 'var(--text-muted)', marginTop: 6, fontWeight: 600 }}>
              {mode === 'performance' ? '● 当前启用' : '○ 点击启用'}
            </div>
          </div>
        </div>
      </div>

      <div className={styles.card}>
        <div className={styles.cardTitle}>自定义模式 (即将支持)</div>
        <div className={styles.hint}>自定义 Prompt 模板，实现书面结构化、Prompt 优化等高级后处理。</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginTop: 10, opacity: 0.5 }}>
          <div className={styles.row}><span className={styles.rowLabel}>📄 书面结构化</span><span className={styles.rowValue}>敬请期待</span></div>
          <div className={styles.row}><span className={styles.rowLabel}>✨ Prompt 优化</span><span className={styles.rowValue}>敬请期待</span></div>
        </div>
      </div>

      <div className={styles.card}>
        <div className={styles.cardTitle}>LLM 润色 Prompt (性能模式)</div>
        <div className={styles.hint} style={{ marginBottom: 8 }}>性能模式下，ASR 原文经此 Prompt 处理后输出。</div>
        <textarea
          readOnly
          style={{
            width: '100%', height: 120, background: 'var(--bg-hover)', border: '1px solid var(--border)',
            borderRadius: 'var(--radius-sm)', padding: 8, fontSize: 11, color: 'var(--text-secondary)',
            resize: 'vertical', fontFamily: 'var(--font-mono)',
          }}
          value={`你是一个语音转文字的后处理助手。\n规则：\n1. 去掉口头禅和填充词（嗯、啊、那个、you know、um）\n2. 修正明显的语音识别错误\n3. 保持原意不变，不要添加内容\n4. 中英文之间加空格\n5. 修正标点符号（全角中文标点）\n6. 保持技术术语原始拼写`}
        />
      </div>
    </>
  )
}

// ─── History Tab ───

function HistoryTab() {
  const [stats, setStats] = useState<HistoryStats | null>(null)
  const [records, setRecords] = useState<HistoryRecord[]>([])
  const [search, setSearch] = useState('')

  useEffect(() => {
    fetch(`${BASE}/v1/stats`, { headers: authHeaders() }).then(r => r.json()).then(setStats).catch(() => {})
    fetch(`${BASE}/v1/history?limit=50`, { headers: authHeaders() }).then(r => r.json()).then(setRecords).catch(() => {})
  }, [])

  const filtered = search
    ? records.filter((r) => ((r.polished_text || '') + (r.raw_text || '')).toLowerCase().includes(search.toLowerCase()))
    : records

  return (
    <>
      <div className={styles.sectionLabel}>HISTORY</div>
      <div className={styles.sectionTitle}>识别历史</div>
      <div className={styles.sectionDesc}>浏览和管理语音识别记录。</div>

      {stats && (
        <div className={styles.historyStats}>
          <div className={styles.statCard}><div className={styles.statLabel}>累计录音</div><div className={styles.statValue}>{stats.total_recordings || 0}</div></div>
          <div className={styles.statCard}><div className={styles.statLabel}>累计时长</div><div className={styles.statValue}>{Math.round(stats.total_duration_min || 0)} 分</div></div>
          <div className={styles.statCard}><div className={styles.statLabel}>今日</div><div className={styles.statValue}>{stats.today_recordings || 0}</div></div>
          <div className={styles.statCard}><div className={styles.statLabel}>平均延迟</div><div className={styles.statValue}>{Math.round(stats.avg_latency_ms || 0)}ms</div></div>
        </div>
      )}

      <div className={styles.searchBar}>
        <input className={styles.searchInput} value={search} onChange={e => setSearch(e.target.value)} placeholder="🔍 搜索记录..." />
        <button className={styles.exportBtn} onClick={() => {
          const today = new Date().toISOString().slice(0, 10)
          window.open(`${BASE}/v1/history/export/csv?date=${today}`, '_blank')
        }}>导出</button>
      </div>

      {filtered.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>{search ? '没有匹配的记录' : '还没有识别记录'}</div>
      ) : (
        filtered.slice(0, 30).map((r) => (
          <div key={r.id} className={styles.historyCard}>
            <div className={styles.historyMeta}>
              <span>{(r.created_at || '').slice(11, 16)}</span>
              <span>⏱ {(r.duration_seconds || 0).toFixed(1)}s</span>
              <span>{r.asr_provider || ''}</span>
              {(r.latency_ms || 0) > 0 && <span>{r.latency_ms}ms</span>}
              {r.agent && <span>@{r.agent}</span>}
            </div>
            <div className={styles.historyText}>{r.polished_text || r.raw_text || '(空)'}</div>
            {r.polished && r.raw_text && r.raw_text !== r.polished_text && (
              <div className={styles.historyRaw}>原始: {r.raw_text}</div>
            )}
            <div className={styles.historyActions}>
              <span className={styles.snippetBtn} onClick={() => navigator.clipboard.writeText(r.polished_text || r.raw_text || '')}>复制</span>
            </div>
          </div>
        ))
      )}
    </>
  )
}

// ─── About Tab ───

function AboutTab() {
  return (
    <>
      <div className={styles.sectionLabel}>ABOUT</div>
      <div className={styles.sectionTitle}>关于</div>
      <div className={styles.sectionDesc}>版本信息与项目链接。</div>

      <div className={styles.aboutCenter}>
        <div style={{ fontSize: 48, marginBottom: 8 }}>🎤</div>
        <div className={styles.aboutVersion}>VoxLog V3</div>
        <div className={styles.aboutSub}>0.1.0 · 会记录的嘴</div>
      </div>

      <div className={styles.card}>
        <div className={styles.row}><span className={styles.rowLabel}>作者</span><span className={styles.rowValue}>OSBORN</span></div>
        <div className={styles.row}><span className={styles.rowLabel}>协议</span><span className={styles.rowValue}>MIT</span></div>
        <div className={styles.row}><span className={styles.rowLabel}>数据</span><span className={styles.rowValue}>~/.voxlog2/</span></div>
      </div>

      <div className={styles.card}>
        <div className={styles.cardTitle}>技术栈</div>
        <div className={styles.row}><span className={styles.rowLabel}>录音</span><span className={styles.rowValue}>Rust cpal (OpenTypeless MIT)</span></div>
        <div className={styles.row}><span className={styles.rowLabel}>ASR</span><span className={styles.rowValue}>Qwen3-ASR-0.6B 4-bit (MLX)</span></div>
        <div className={styles.row}><span className={styles.rowLabel}>润色</span><span className={styles.rowValue}>OpenAI GPT-4o-mini</span></div>
        <div className={styles.row}><span className={styles.rowLabel}>词典</span><span className={styles.rowValue}>terms.json</span></div>
        <div className={styles.row}><span className={styles.rowLabel}>存储</span><span className={styles.rowValue}>SQLite + FTS5</span></div>
        <div className={styles.row}><span className={styles.rowLabel}>前端</span><span className={styles.rowValue}>React + Tauri v2</span></div>
      </div>
    </>
  )
}
