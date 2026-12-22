import styles from './StateMessage.module.css'

// The three states every data page shows (requirement R4).

export function Loading({ text = 'Loading...' }) {
  return (
    <div className={styles.box} role="status">
      <span className={styles.spinner} aria-hidden="true" />
      {text}
    </div>
  )
}

export function ErrorMessage({ error, onRetry }) {
  if (!error) return null
  return (
    <div className={`${styles.box} ${styles.error}`} role="alert">
      <strong>Something went wrong.</strong> {error.message}
      {onRetry && (
        <>
          {' '}
          <button type="button" className="secondary" onClick={onRetry}>
            Try again
          </button>
        </>
      )}
    </div>
  )
}

export function EmptyState({ children }) {
  return <div className={styles.box}>{children}</div>
}
