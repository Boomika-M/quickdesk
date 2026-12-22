import { Link } from 'react-router-dom'
import { formatDateTime } from '../utils/format'
import { PriorityBadge } from './PriorityBadge'
import { StatusBadge } from './StatusBadge'
import styles from './TicketCard.module.css'

// One ticket in a list. The whole card links to the detail page (requirement R3).
export function TicketCard({ ticket }) {
  return (
    <Link to={`/tickets/${ticket.id}`} className={`${styles.card} ${styles[ticket.priority]}`}>
      <div className={styles.top}>
        <h3 className={styles.title}>
          <span className={styles.number}>#{ticket.id}</span> {ticket.title}
        </h3>
        <div className={styles.badges}>
          <PriorityBadge priority={ticket.priority} />
          <StatusBadge status={ticket.status} />
        </div>
      </div>
      <p className={styles.meta}>
        <span>{ticket.category}</span>
        <span>By {ticket.requester}</span>
        <span>{ticket.assignee ? `Assigned to ${ticket.assignee}` : 'Not assigned'}</span>
        <span>{formatDateTime(ticket.created_at)}</span>
      </p>
    </Link>
  )
}
