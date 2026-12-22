import { EmptyState, ErrorMessage, Loading } from '../components/StateMessage'
import { TicketCard } from '../components/TicketCard'
import { useFetch } from '../hooks/useFetch'
import styles from './Page.module.css'

// Every Open ticket, most urgent first, then oldest first.
export function AgentQueuePage() {
  const { data: tickets, loading, error, reload } = useFetch('/tickets?status=Open&sort=priority')

  if (loading && !tickets) return <Loading text="Loading the queue..." />
  if (error) return <ErrorMessage error={error} onRetry={reload} />
  if (tickets.length === 0) return <EmptyState>The open queue is empty.</EmptyState>

  return (
    <>
      <p className={styles.count}>{tickets.length} open tickets</p>
      <ul className={styles.list}>
        {tickets.map((ticket) => (
          <li key={ticket.id}>
            <TicketCard ticket={ticket} />
          </li>
        ))}
      </ul>
    </>
  )
}
