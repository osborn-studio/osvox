import styles from './OrgDashboard.module.css'

const timelineItems = [
  { time: '09:14', title: 'Capture synced', meta: 'configured workspaces only' },
  { time: '10:02', title: 'Agent notes updated', meta: 'private paths excluded' },
  { time: '11:27', title: 'Project checkpoint', meta: 'report draft ready' },
]

const teamItems = [
  { label: 'Active agents', value: '4' },
  { label: 'Open handoffs', value: '7' },
  { label: 'Blocked tasks', value: '1' },
]

const queryResults = [
  'Latest org-collab events indexed',
  'Workspace policy matched 3 sources',
  'No private or secret material returned',
]

export function OrgDashboard() {
  return (
    <main className={styles.dashboard} aria-labelledby="org-dashboard-title">
      <header className={styles.header}>
        <div>
          <p className={styles.eyebrow}>Vox Agent</p>
          <h1 id="org-dashboard-title">Team / Org Status</h1>
        </div>
        <div className={styles.statusGroup} aria-label="Org safety status">
          <span className={`${styles.statusPill} ${styles.ok}`}>Capture on</span>
          <span className={styles.statusPill}>Configured workspaces only</span>
          <span className={`${styles.statusPill} ${styles.locked}`}>Private protected</span>
          <span className={`${styles.statusPill} ${styles.locked}`}>Secrets protected</span>
        </div>
      </header>

      <section className={styles.grid} aria-label="Org collaboration overview">
        <article className={styles.panel}>
          <div className={styles.panelHeader}>
            <h2>Personal Timeline</h2>
            <span>Today</span>
          </div>
          <ol className={styles.timeline}>
            {timelineItems.map((item) => (
              <li key={`${item.time}-${item.title}`}>
                <time>{item.time}</time>
                <div>
                  <strong>{item.title}</strong>
                  <span>{item.meta}</span>
                </div>
              </li>
            ))}
          </ol>
        </article>

        <article className={styles.panel}>
          <div className={styles.panelHeader}>
            <h2>Team Dashboard</h2>
            <span>Live shape</span>
          </div>
          <dl className={styles.metrics}>
            {teamItems.map((item) => (
              <div key={item.label}>
                <dt>{item.label}</dt>
                <dd>{item.value}</dd>
              </div>
            ))}
          </dl>
        </article>

        <article className={styles.panel}>
          <div className={styles.panelHeader}>
            <h2>Project Report</h2>
            <span>Draft</span>
          </div>
          <div className={styles.report}>
            <strong>Org-collab minimum surface</strong>
            <p>Entry point is ready for timeline, dashboard, report, and retrieval-backed results.</p>
          </div>
        </article>

        <article className={styles.panel}>
          <div className={styles.panelHeader}>
            <h2>Query Results</h2>
            <span>Policy checked</span>
          </div>
          <ul className={styles.results}>
            {queryResults.map((result) => (
              <li key={result}>{result}</li>
            ))}
          </ul>
        </article>
      </section>
    </main>
  )
}
