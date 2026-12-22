import styles from './Badge.module.css'

// Coloured label for Low, Medium, High or Critical (requirement R3).
export function PriorityBadge({ priority }) {
  return (
    <span className={`${styles.badge} ${styles[priority] ?? ''}`} title="Priority">
      {priority}
    </span>
  )
}
