import { EmptyState, ErrorMessage, Loading } from '../components/StateMessage'
import { useFetch } from '../hooks/useFetch'
import { statusLabel } from '../utils/format'
import pageStyles from './Page.module.css'
import styles from './AdminPages.module.css'

// A simple horizontal bar per row, scaled to the largest value.
function BarList({ rows, label }) {
  const largest = Math.max(1, ...rows.map(([, value]) => value))
  return (
    <ul className={styles.bars} aria-label={label}>
      {rows.map(([name, value]) => (
        <li key={name}>
          <div className={styles.barLabel}>
            <span>{name}</span>
            <strong>{value}</strong>
          </div>
          <div className={styles.barTrack}>
            <div className={styles.barFill} style={{ width: `${(value / largest) * 100}%` }} />
          </div>
        </li>
      ))}
    </ul>
  )
}

// Counts, average resolution time and workload (GET /api/reports/summary).
// The page is admin only, and the server refuses everyone else with 403.
export function AdminReportsPage() {
  const { data: report, loading, error, reload } = useFetch('/reports/summary')

  if (loading && !report) return <Loading text="Loading reports..." />
  if (error) return <ErrorMessage error={error} onRetry={reload} />

  const statuses = Object.entries(report.by_status)
  const hours = Object.entries(report.avg_resolution_hours)
  const workload = Object.entries(report.workload)
  const categories = Object.entries(report.by_category)

  return (
    <section>
      <div className={pageStyles.header}>
        <h1>Reports</h1>
        <button type="button" className="secondary" onClick={reload}>
          Refresh
        </button>
      </div>

      <div className={styles.stats}>
        <div className={`card ${styles.stat}`}>
          <span className={styles.statValue}>{report.total_tickets}</span>
          <span className={styles.statLabel}>Total tickets</span>
        </div>
        {statuses.map(([status, count]) => (
          <div key={status} className={`card ${styles.stat}`}>
            <span className={styles.statValue}>{count}</span>
            <span className={styles.statLabel}>{statusLabel(status)}</span>
          </div>
        ))}
      </div>

      <div className={styles.grid}>
        <div className="card">
          <h2>Average resolution time</h2>
          {hours.length === 0 ? (
            <EmptyState>No resolved tickets yet.</EmptyState>
          ) : (
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>Category</th>
                  <th className={styles.number}>Hours</th>
                </tr>
              </thead>
              <tbody>
                {hours.map(([category, value]) => (
                  <tr key={category}>
                    <td>{category}</td>
                    <td className={styles.number}>{value.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="card">
          <h2>Workload per agent</h2>
          {workload.length === 0 ? (
            <EmptyState>No agents yet.</EmptyState>
          ) : (
            <BarList rows={workload} label="Tickets assigned to each agent" />
          )}
        </div>

        <div className="card">
          <h2>Tickets per category</h2>
          {categories.length === 0 ? (
            <EmptyState>No tickets yet.</EmptyState>
          ) : (
            <BarList rows={categories} label="Tickets per category" />
          )}
        </div>
      </div>
    </section>
  )
}
