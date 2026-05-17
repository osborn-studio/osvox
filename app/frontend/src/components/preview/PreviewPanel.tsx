import styles from './PreviewPanel.module.css'

interface PreviewPanelProps {
  filePath: string
  onClose: () => void
}

export function PreviewPanel({ filePath, onClose }: PreviewPanelProps) {
  const fileName = filePath.split('/').pop() || ''
  const content = filePath
    ? `# Preview\n\nFile: ${filePath}\n\n(Content loading not yet connected)`
    : ''

  return (
    <div className={styles.panel}>
      {/* Header */}
      <div className={styles.header}>
        <span className={styles.icon}>📄</span>
        <span className={styles.fileName}>{fileName}</span>
        <div className={styles.spacer} />
        <button className={styles.btn} title="Copy path">📋</button>
        <button className={styles.btn} title="Open in Finder">📂</button>
        <button className={styles.btn} onClick={onClose}>✕</button>
      </div>

      {/* Path */}
      <div className={styles.path}>{filePath}</div>

      {/* Content */}
      <div className={styles.content}>
        <div className={styles.markdown}>{content}</div>
      </div>
    </div>
  )
}
