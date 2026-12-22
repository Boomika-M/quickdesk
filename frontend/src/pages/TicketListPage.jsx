import { useReducer } from 'react'
import { Link } from 'react-router-dom'
import { FilterBar } from '../components/FilterBar'
import { EmptyState, ErrorMessage, Loading } from '../components/StateMessage'
import { TicketCard } from '../components/TicketCard'
import { useAuth } from '../hooks/useAuth'
import { useFetch } from '../hooks/useFetch'
import { filtersReducer, initialFilters, ticketListPath } from '../reducers/filtersReducer'
import styles from './Page.module.css'

// Employees see their own tickets; agents and admins see all of them.
// The server decides which tickets come back, not this page.
export function TicketListPage() {
  const { user } = useAuth()
  const [filters, dispatch] = useReducer(filtersReducer, initialFilters)
  // Every filter change makes a new path, so useFetch cancels the old request.
  const { data: tickets, loading, error, reload } = useFetch(ticketListPath(filters))

  return (
    <section>
      <div className={styles.header}>
        <h1>{user.role === 'employee' ? 'My tickets' : 'All tickets'}</h1>
        {user.role === 'employee' && (
          <Link to="/tickets/new" className={styles.buttonLink}>
            + New ticket
          </Link>
        )}
      </div>

      <FilterBar filters={filters} dispatch={dispatch} />

      {loading && <Loading text="Loading tickets..." />}
      {!loading && <ErrorMessage error={error} onRetry={reload} />}
      {!loading && !error && tickets && tickets.length === 0 && (
        <EmptyState>No tickets match these filters.</EmptyState>
      )}
      {!loading && !error && tickets && tickets.length > 0 && (
        <>
          <p className={styles.count}>
            {tickets.length} {tickets.length === 1 ? 'ticket' : 'tickets'}
          </p>
          <ul className={styles.list}>
            {tickets.map((ticket) => (
              <li key={ticket.id}>
                <TicketCard ticket={ticket} />
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}
