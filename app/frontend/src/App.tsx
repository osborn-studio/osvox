import { useState } from 'react'
import { Sidebar } from './components/sidebar/Sidebar'
import { ChatArea } from './components/chat/ChatArea'
import { PreviewPanel } from './components/preview/PreviewPanel'
import { InputBar } from './components/input/InputBar'
import { Toolbar } from './components/common/Toolbar'
import { Settings } from './components/settings/Settings'
import { OrgDashboard } from './components/org/OrgDashboard'
import styles from './App.module.css'

type MainView = 'team' | 'org'

export default function App() {
  const [showSidebar, setShowSidebar] = useState(true)
  const [showPreview, setShowPreview] = useState(false)
  const [showSettings, setShowSettings] = useState(false)
  const [previewPath, setPreviewPath] = useState('')
  const [selectedAgent, setSelectedAgent] = useState('claude-code')
  const [activeView, setActiveView] = useState<MainView>('team')

  const handleFileTap = (path: string) => {
    setPreviewPath(path)
    setShowPreview(true)
  }

  return (
    <div className={styles.layout}>
      {showSidebar && (
        <>
          <Sidebar
            selectedAgent={selectedAgent}
            onSelectAgent={setSelectedAgent}
            onOpenSettings={() => setShowSettings(true)}
          />
          <div className={styles.divider} />
        </>
      )}

      <div className={styles.center}>
        <Toolbar
          title={activeView === 'team' ? selectedAgent : 'Vox Agent Org'}
          showSidebar={showSidebar}
          showPreview={showPreview}
          onToggleSidebar={() => setShowSidebar(!showSidebar)}
          onTogglePreview={() => setShowPreview(!showPreview)}
        />
        <nav className={styles.viewTabs} aria-label="Vox Agent views">
          <button
            className={`${styles.viewTab} ${activeView === 'team' ? styles.active : ''}`}
            type="button"
            onClick={() => setActiveView('team')}
          >
            Team view
          </button>
          <button
            className={`${styles.viewTab} ${activeView === 'org' ? styles.active : ''}`}
            type="button"
            onClick={() => setActiveView('org')}
          >
            Org view
          </button>
        </nav>
        <div className={styles.dividerH} />
        {activeView === 'team' ? (
          <>
            <ChatArea agent={selectedAgent} onFileTap={handleFileTap} />
            <div className={styles.dividerH} />
            <InputBar agent={selectedAgent} />
          </>
        ) : (
          <OrgDashboard />
        )}
      </div>

      {showPreview && (
        <>
          <div className={styles.divider} />
          <PreviewPanel
            filePath={previewPath}
            onClose={() => setShowPreview(false)}
          />
        </>
      )}

      {showSettings && <Settings onClose={() => setShowSettings(false)} />}
    </div>
  )
}
