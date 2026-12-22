import { useState } from 'react'
import { apiFetch } from '../api/client'
import { EmptyState, ErrorMessage, Loading } from '../components/StateMessage'
import { TicketCard } from '../components/TicketCard'
import { useAuth } from '../hooks/useAuth'
import { useFetch } from '../hooks/useFetch'
import pageStyles from './Page.module.css'
import styles from './AgentPages.module.css'

// Next ticket from the priority queue (D1), take it, and undo (D2).
export function AgentDashboard() {
  const { user, token } = useAuth()
  const next = useFetch('/agent/next')
  const actions = useFetch('/agent/actions')
  const mine = useFetch('/tickets?status=InProgress&sort=priority')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [message, setMessage] = useState('')

  function reloadAll() {
    next.reload()
    actions.reload()
    mine.reload()
  }

  // work() returns the text to show when it succeeds.
  async function run(work) {
    setBusy(true)
    setError(null)
    setMessage('')
    try {
      setMessage(await work())
      reloadAll()
    } catch (problem) {
      setError(problem)
    } finally {
      setBusy(false)
    }
  }

  function takeNext() {
    const ticket = next.data.ticket
    // Assign to me and start work: two actions on my undo stack.
    return run(async () => {
      await apiFetch(`/tickets/${ticket.id}`, {
        method: 'PATCH',
        token,
        body: { assignee_id: user.id, status: 'InProgress' },
      })
      return `You took ticket ${ticket.id}.`
    })
  }

  function undo() {
    return run(async () => {
      const result = await apiFetch('/agent/undo', { method: 'POST', token })
      return `Undone: ${result.undone.text}`
    })
  }

  function resolve(ticketId) {
    return run(async () => {
      await apiFetch(`/tickets/${ticketId}`, {
        method: 'PATCH',
        token,
        body: { status: 'Resolved' },
      })
      return `Ticket ${ticketId} resolved.`
    })
  }

  const myTickets = (mine.data ?? []).filter((ticket) => ticket.assignee_id === user.id)
  const stack = actions.data ?? []

  return (
    <div className={styles.grid}>
      <div className={styles.column}>
        <ErrorMessage error={error} />
        {message && <p className={pageStyles.success}>{message}</p>}

        <div className="card">
          <h2>Next ticket</h2>
          {next.loading && !next.data && <Loading />}
          <ErrorMessage error={next.error} onRetry={next.reload} />
          {next.data && (
            <>
              <ul className={styles.waiting} aria-label="Open tickets waiting per priority">
                {Object.entries(next.data.waiting).map(([priority, count]) => (
                  <li key={priority}>
                    <strong>{count}</strong>
                    {priority}
                  </li>
                ))}
              </ul>
              {next.data.ticket ? (
                <>
                  <TicketCard ticket={next.data.ticket} />
                  <div className={styles.buttons}>
                    <button type="button" onClick={takeNext} disabled={busy}>
                      Take this ticket
                    </button>
                  </div>
                </>
              ) : (
                <EmptyState>No open tickets are waiting. Well done!</EmptyState>
              )}
            </>
          )}
        </div>

        <div className="card">
          <h2>My tickets in progress</h2>
          {mine.loading && !mine.data && <Loading />}
          <ErrorMessage error={mine.error} onRetry={mine.reload} />
          {mine.data && myTickets.length === 0 && (
            <EmptyState>You have no tickets in progress.</EmptyState>
          )}
          <ul className={pageStyles.list}>
            {myTickets.map((ticket) => (
              <li key={ticket.id}>
                <TicketCard ticket={ticket} />
                <div className={styles.buttons}>
                  <button
                    type="button"
                    className="secondary"
                    disabled={busy}
                    onClick={() => resolve(ticket.id)}
                  >
                    Mark resolved
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="card">
        <h2>Undo</h2>
        <p className={pageStyles.hint}>Your last 5 actions, newest at the bottom.</p>
        {actions.loading && !actions.data && <Loading />}
        <ErrorMessage error={actions.error} onRetry={actions.reload} />
        {actions.data && stack.length === 0 && <EmptyState>Nothing to undo.</EmptyState>}
        {stack.length > 0 && (
          <ol className={styles.actions}>
            {stack.map((action, index) => (
              <li
                key={`${index}-${action.text}`}
                className={index === stack.length - 1 ? styles.latest : undefined}
              >
                {action.text}
              </li>
            ))}
          </ol>
        )}
        <div className={styles.buttons}>
          <button type="button" onClick={undo} disabled={busy || stack.length === 0}>
            Undo last action
          </button>
        </div>
      </div>
    </div>
  )
}
