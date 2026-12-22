import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiFetch } from '../api/client'
import { ErrorMessage, Loading } from '../components/StateMessage'
import { useAuth } from '../hooks/useAuth'
import { useFetch } from '../hooks/useFetch'
import { flattenCategories, indentedName } from '../utils/categories'
import { PRIORITIES } from '../utils/format'
import styles from './Page.module.css'

const EMPTY_FORM = { title: '', description: '', category_id: '', priority: 'Medium' }

// The same rules as the server (requirement R6). The server checks again.
export function validateTicket(form) {
  const errors = {}
  if (form.title.trim().length < 5) errors.title = 'Title must be at least 5 characters'
  if (form.description.trim().length < 20) {
    errors.description = 'Description must be at least 20 characters'
  }
  if (!form.category_id) errors.category_id = 'Category is required'
  return errors
}

// "Possible duplicate of ticket 1" -> 1, so we can link to the earlier ticket.
function duplicateId(message) {
  const match = /ticket (\d+)/.exec(message)
  return match ? match[1] : null
}

export function NewTicketPage() {
  const { token } = useAuth()
  const navigate = useNavigate()
  const { data: tree, loading, error, reload } = useFetch('/categories/tree')
  const [form, setForm] = useState(EMPTY_FORM)
  const [touched, setTouched] = useState({})
  const [serverError, setServerError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const errors = validateTicket(form)
  const hasErrors = Object.keys(errors).length > 0

  function handleChange(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
  }

  function handleBlur(event) {
    setTouched((current) => ({ ...current, [event.target.name]: true }))
  }

  // Show a field's message after the user has left the field once.
  function showError(field) {
    return touched[field] && errors[field] ? (
      <p className="field-error" id={`${field}-error`}>
        {errors[field]}
      </p>
    ) : null
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setTouched({ title: true, description: true, category_id: true })
    setServerError(null)
    if (hasErrors) return

    setSubmitting(true)
    try {
      const ticket = await apiFetch('/tickets', {
        method: 'POST',
        token,
        body: { ...form, category_id: Number(form.category_id) },
      })
      navigate(`/tickets/${ticket.id}`, { state: { created: true } })
    } catch (problem) {
      setServerError(problem)
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) return <Loading text="Loading categories..." />
  if (error) return <ErrorMessage error={error} onRetry={reload} />

  const categories = flattenCategories(tree)
  const original = serverError?.code === 'DUPLICATE_TICKET' ? duplicateId(serverError.message) : null

  return (
    <section>
      <div className={styles.header}>
        <h1>New ticket</h1>
      </div>

      <form className={`${styles.form} card`} onSubmit={handleSubmit} noValidate>
        {serverError && (
          <div>
            <ErrorMessage error={serverError} />
            {original && (
              <p className={styles.hint}>
                <Link to={`/tickets/${original}`}>Open ticket {original}</Link> to follow it
                instead.
              </p>
            )}
          </div>
        )}

        <div>
          <label htmlFor="title">Title</label>
          <input
            id="title"
            name="title"
            maxLength={200}
            placeholder="For example: Laptop will not start"
            value={form.title}
            onChange={handleChange}
            onBlur={handleBlur}
            aria-invalid={Boolean(touched.title && errors.title)}
            aria-describedby="title-error"
          />
          {showError('title')}
        </div>

        <div>
          <label htmlFor="description">Description</label>
          <textarea
            id="description"
            name="description"
            rows={5}
            maxLength={5000}
            placeholder="What happened, since when, and what you already tried"
            value={form.description}
            onChange={handleChange}
            onBlur={handleBlur}
            aria-invalid={Boolean(touched.description && errors.description)}
            aria-describedby="description-error"
          />
          <p className={styles.hint}>{form.description.trim().length} characters (at least 20)</p>
          {showError('description')}
        </div>

        <div>
          <label htmlFor="category_id">Category</label>
          <select
            id="category_id"
            name="category_id"
            value={form.category_id}
            onChange={handleChange}
            onBlur={handleBlur}
            aria-invalid={Boolean(touched.category_id && errors.category_id)}
            aria-describedby="category_id-error"
          >
            <option value="">Choose a category</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {indentedName(category)}
              </option>
            ))}
          </select>
          {showError('category_id')}
        </div>

        <div>
          <label htmlFor="priority">Priority</label>
          <select id="priority" name="priority" value={form.priority} onChange={handleChange}>
            {PRIORITIES.map((priority) => (
              <option key={priority} value={priority}>
                {priority}
              </option>
            ))}
          </select>
        </div>

        <div className={styles.formActions}>
          <button type="submit" disabled={submitting}>
            {submitting ? 'Sending...' : 'Raise ticket'}
          </button>
          <button type="button" className="secondary" onClick={() => navigate('/tickets')}>
            Cancel
          </button>
        </div>
      </form>
    </section>
  )
}
