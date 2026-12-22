import { useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { apiFetch } from '../api/client'
import { PriorityBadge } from '../components/PriorityBadge'
import { EmptyState, ErrorMessage, Loading } from '../components/StateMessage'
import { StatusBadge } from '../components/StatusBadge'
import { Timeline } from '../components/Timeline'
import { useAuth } from '../hooks/useAuth'
import { useFetch } from '../hooks/useFetch'
import { formatDateTime, statusLabel } from '../utils/format'
import pageStyles from './Page.module.css'
import styles from './TicketDetailPage.module.css'

// Buttons an agent sees for each allowed move (the server checks the rules).
const ACTION_TEXT = {
  InProgress: 'Start work',
  Resolved: 'Mark resolved',
  Closed: 'Close',
  Open: 'Reopen',
}

function AgentPanel({ ticket, onChanged }) {
  const { token } = useAuth()
  const { data: agents } = useFetch('/agents')
  const [assignee, setAssignee] = useState(ticket.assignee_id ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function send(change) {
    setBusy(true)
    setError(null)
    try {
      await apiFetch(`/tickets/${ticket.id}`, { method: 'PATCH', token, body: change })
      onChanged()
    } catch (problem) {
      setError(problem)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card">
      <h2>Agent actions</h2>
      <ErrorMessage error={error} />
      <div className={styles.actions}>
        {ticket.allowed_next_statuses.map((status) => (
          <button key={status} type="button" disabled={busy} onClick={() => send({ status })}>
            {ACTION_TEXT[status] ?? statusLabel(status)}
          </button>
        ))}
        {ticket.allowed_next_statuses.length === 0 && <p>This ticket is closed.</p>}
      </div>

      <form
        className={styles.assign}
        style={{ marginTop: '1rem' }}
        onSubmit={(event) => {
          event.preventDefault()
          if (assignee) send({ assignee_id: Number(assignee) })
        }}
      >
        <label htmlFor="assignee" className="visually-hidden">
          Assign to
        </label>
        <select id="assignee" value={assignee} onChange={(event) => setAssignee(event.target.value)}>
          <option value="">Choose an agent</option>
          {(agents ?? []).map((agent) => (
            <option key={agent.id} value={agent.id}>
              {agent.name}
            </option>
          ))}
        </select>
        <button type="submit" className="secondary" disabled={busy || !assignee}>
          Assign
        </button>
      </form>
    </div>
  )
}

function CommentForm({ ticketId, onAdded }) {
  const { token } = useAuth()
  const [body, setBody] = useState('')
  const [error, setError] = useState(null)
  const [sending, setSending] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (!body.trim()) {
      setError({ message: 'Write a comment first' })
      return
    }
    setSending(true)
    setError(null)
    try {
      await apiFetch(`/tickets/${ticketId}/comments`, { method: 'POST', token, body: { body } })
      setBody('')
      onAdded()
    } catch (problem) {
      setError(problem)
    } finally {
      setSending(false)
    }
  }

  return (
    <form className={pageStyles.form} onSubmit={handleSubmit} noValidate>
      <div>
        <label htmlFor="comment">Add a comment</label>
        <textarea
          id="comment"
          rows={3}
          maxLength={2000}
          value={body}
          onChange={(event) => setBody(event.target.value)}
        />
        {error && <p className="field-error">{error.message}</p>}
      </div>
      <div>
        <button type="submit" disabled={sending}>
          {sending ? 'Sending...' : 'Add comment'}
        </button>
      </div>
    </form>
  )
}

export function TicketDetailPage() {
  const { id } = useParams() // the :id in /tickets/:id
  const { user } = useAuth()
  const location = useLocation()
  const ticketRequest = useFetch(`/tickets/${id}`)
  const historyRequest = useFetch(`/tickets/${id}/history`)
  const isAgent = user.role === 'agent' || user.role === 'admin'

  function reloadAll() {
    ticketRequest.reload()
    historyRequest.reload()
  }

  if (ticketRequest.loading && !ticketRequest.data) return <Loading text="Loading ticket..." />
  if (ticketRequest.error) {
    if (ticketRequest.error.status === 404 || ticketRequest.error.status === 422) {
      return (
        <EmptyState>
          Ticket {id} does not exist. <Link to="/tickets">Back to tickets</Link>
        </EmptyState>
      )
    }
    return <ErrorMessage error={ticketRequest.error} onRetry={ticketRequest.reload} />
  }

  const ticket = ticketRequest.data
  return (
    <section>
      <p>
        <Link to="/tickets">&larr; Back to tickets</Link>
      </p>
      {location.state?.created && (
        <p className={pageStyles.success}>Ticket {ticket.id} was created.</p>
      )}

      <div className={pageStyles.header}>
        <h1>
          #{ticket.id} {ticket.title}
        </h1>
      </div>

      <div className={styles.layout}>
        <div className={styles.column}>
          <div className="card">
            <div className={styles.badges}>
              <PriorityBadge priority={ticket.priority} />
              <StatusBadge status={ticket.status} />
            </div>
            <p className={styles.description}>{ticket.description}</p>
          </div>

          <div className="card">
            <h2>Comments</h2>
            {ticket.comments.length === 0 ? (
              <p>No comments yet.</p>
            ) : (
              <ul className={styles.comments}>
                {ticket.comments.map((comment) => (
                  <li key={comment.id} className={styles.comment}>
                    <p className={styles.commentMeta}>
                      <strong>{comment.author}</strong> · {formatDateTime(comment.created_at)}
                    </p>
                    <p className={styles.commentBody}>{comment.body}</p>
                  </li>
                ))}
              </ul>
            )}
            <CommentForm ticketId={ticket.id} onAdded={reloadAll} />
          </div>
        </div>

        <div className={styles.column}>
          <div className="card">
            <h2>Details</h2>
            <dl className={styles.facts}>
              <dt>Category</dt>
              <dd>{ticket.category}</dd>
              <dt>Requester</dt>
              <dd>{ticket.requester}</dd>
              <dt>Assignee</dt>
              <dd>{ticket.assignee ?? 'Not assigned'}</dd>
              <dt>Created</dt>
              <dd>{formatDateTime(ticket.created_at)}</dd>
              {ticket.resolved_at && (
                <>
                  <dt>Resolved</dt>
                  <dd>{formatDateTime(ticket.resolved_at)}</dd>
                </>
              )}
            </dl>
          </div>

          {isAgent && (
            // key: start the panel fresh when the ticket changes
            <AgentPanel
              key={`${ticket.id}-${ticket.status}-${ticket.assignee_id}`}
              ticket={ticket}
              onChanged={reloadAll}
            />
          )}

          <div className="card">
            <h2>History</h2>
            {historyRequest.loading && !historyRequest.data && <Loading />}
            <ErrorMessage error={historyRequest.error} onRetry={historyRequest.reload} />
            {historyRequest.data && <Timeline events={historyRequest.data.events} />}
          </div>
        </div>
      </div>
    </section>
  )
}
