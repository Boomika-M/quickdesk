import { Link } from 'react-router-dom'
import styles from './LoginPage.module.css'

// Shown for any address that does not match a route.
export function NotFoundPage() {
  return (
    <div className={styles.page}>
      <div className={`${styles.box} card`}>
        <h1 className={styles.brand}>404</h1>
        <p className={styles.subtitle}>This page does not exist.</p>
        <Link to="/">Go to QuickDesk</Link>
      </div>
    </div>
  )
}
