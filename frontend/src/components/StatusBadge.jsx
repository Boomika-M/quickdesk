import { statusLabel } from '../utils/format'
import styles from './Badge.module.css'

// Coloured label for Open, InProgress, Resolved or Closed (requirement R3).
export function StatusBadge({ status }) {
  return (
    <span className={`${styles.badge} ${styles[status] ?? ''}`} title="Status">
      {statusLabel(status)}
    </span>
  )
}
