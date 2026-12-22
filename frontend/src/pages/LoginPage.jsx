import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ErrorMessage } from '../components/StateMessage'
import { useAuth } from '../hooks/useAuth'
import pageStyles from './Page.module.css'
import styles from './LoginPage.module.css'

// Where each role lands after logging in.
export function homeFor(user) {
  return user.role === 'employee' ? '/tickets' : '/agent'
}

function validate(email, password) {
  const errors = {}
  if (!email.trim()) errors.email = 'Email is required'
  else if (!email.includes('@')) errors.email = 'Enter a valid email address'
  if (!password) errors.password = 'Password is required'
  return errors
}

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  if (user) {
    return <Navigate to={homeFor(user)} replace />
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = validate(email, password)
    setErrors(found)
    setServerError(null)
    if (Object.keys(found).length > 0) return

    setSubmitting(true)
    try {
      const loggedIn = await login(email.trim(), password)
      navigate(location.state?.from ?? homeFor(loggedIn), { replace: true })
    } catch (error) {
      setServerError(error)
      setPassword('') // never keep a wrong password in the form
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className={styles.page}>
      <div className={`${styles.box} card`}>
        <h1 className={styles.brand}>QuickDesk</h1>
        <p className={styles.subtitle}>IT support for Brightway Solutions</p>

        <form className={pageStyles.form} onSubmit={handleSubmit} noValidate>
          <ErrorMessage error={serverError} />
          <div>
            <label htmlFor="email">Email</label>
            <input
              id="email"
              type="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              aria-invalid={Boolean(errors.email)}
            />
            {errors.email && <p className="field-error">{errors.email}</p>}
          </div>
          <div>
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              aria-invalid={Boolean(errors.password)}
            />
            {errors.password && <p className="field-error">{errors.password}</p>}
          </div>
          <button type="submit" className={styles.submit} disabled={submitting}>
            {submitting ? 'Logging in...' : 'Log in'}
          </button>
        </form>

        <p className={styles.users}>
          Sample users (synthetic data): dev@, asha@, meena@ (employees), kiran@, latha@
          (agents) and nisha@ (admin), all at brightway.example. The demo password is in the
          README.
        </p>
      </div>
    </div>
  )
}
