import { NavLink, Outlet } from 'react-router-dom'
import styles from './AgentPages.module.css'

function tabClass({ isActive }) {
  return isActive ? `${styles.tab} ${styles.activeTab}` : styles.tab
}

// The agent area is a nested route (requirement R2):
//   /agent        -> AgentDashboard
//   /agent/queue  -> AgentQueuePage
// This layout stays on screen and the child page appears in <Outlet />.
export function AgentLayout() {
  return (
    <section>
      <h1>Agent area</h1>
      <nav className={styles.tabs} aria-label="Agent area">
        <NavLink to="/agent" end className={tabClass}>
          Dashboard
        </NavLink>
        <NavLink to="/agent/queue" className={tabClass}>
          Open queue
        </NavLink>
      </nav>
      <Outlet />
    </section>
  )
}
