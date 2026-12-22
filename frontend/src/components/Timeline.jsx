import { formatDateTime } from '../utils/format'
import styles from './Timeline.module.css'

// The history of a ticket, oldest first (requirement R3).
// `events` comes from GET /api/tickets/{id}/history, which walks the
// linked-list audit trail on the server (D5).
export function Timeline({ events }) {
  if (events.length === 0) {
    return <p>No history yet.</p>
  }
  return (
    <ol className={styles.list}>
      {events.map((event, index) => (
        // Events have no id of their own and never change order, so the
        // position plus the time is a stable key.
        <li key={`${index}-${event.created_at}`} className={styles.item}>
          <p className={styles.text}>{event.text}</p>
          <p className={styles.time}>{formatDateTime(event.created_at)}</p>
        </li>
      ))}
      <li className={styles.end}>end</li>
    </ol>
  )
}
