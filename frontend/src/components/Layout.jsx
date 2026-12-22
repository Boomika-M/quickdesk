import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import styles from './Layout.module.css'

function linkClass({ isActive }) {
  return isActive ? `${styles.link} ${styles.active}` : styles.link
}

// Top bar with the links each role can use, and the current page below it.
export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const isAgent = user.role === 'agent' || user.role === 'admin'

  function handleLogout() {
    logout()
    navigate('/login')
  }

  return (
    <>
      <header className={styles.header}>
        <div className={styles.inner}>
          <NavLink to="/" className={styles.brand}>
            QuickDesk
          </NavLink>
          <nav className={styles.nav} aria-label="Main">
            <NavLink to="/tickets" end className={linkClass}>
              Tickets
            </NavLink>
            {user.role === 'employee' && (
              <NavLink to="/tickets/new" className={linkClass}>
                New ticket
              </NavLink>
            )}
            {isAgent && (
              <NavLink to="/agent" className={linkClass}>
                Agent dashboard
              </NavLink>
            )}
            {user.role === 'admin' && (
              <>
                <NavLink to="/admin/reports" className={linkClass}>
                  Reports
                </NavLink>
                <NavLink to="/admin/categories" className={linkClass}>
                  Categories
                </NavLink>
              </>
            )}
          </nav>
          <div className={styles.user}>
            <span>
              {user.name} <span className={styles.role}>({user.role})</span>
            </span>
            <button type="button" className={styles.logout} onClick={handleLogout}>
              Log out
            </button>
          </div>
        </div>
      </header>
      <main className={styles.main}>
        <Outlet />
      </main>
    </>
  )
}
