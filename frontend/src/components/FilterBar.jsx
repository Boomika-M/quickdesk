import { PRIORITIES, STATUSES, statusLabel } from '../utils/format'
import styles from './FilterBar.module.css'

// Filter controls for the ticket list (requirement R3).
// It does not keep its own state: it shows `filters` and sends every change
// to the reducer through `dispatch`.
export function FilterBar({ filters, dispatch }) {
  return (
    <form className={`${styles.bar} card`} onSubmit={(event) => event.preventDefault()}>
      <div className={`${styles.field} ${styles.search}`}>
        <label htmlFor="filter-search">Search title</label>
        <input
          id="filter-search"
          type="search"
          placeholder="For example: VPN"
          maxLength={100}
          value={filters.search}
          onChange={(event) => dispatch({ type: 'SET_SEARCH', value: event.target.value })}
        />
      </div>

      <div className={styles.field}>
        <label htmlFor="filter-status">Status</label>
        <select
          id="filter-status"
          value={filters.status}
          onChange={(event) => dispatch({ type: 'SET_STATUS', value: event.target.value })}
        >
          <option value="">All</option>
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {statusLabel(status)}
            </option>
          ))}
        </select>
      </div>

      <div className={styles.field}>
        <label htmlFor="filter-priority">Priority</label>
        <select
          id="filter-priority"
          value={filters.priority}
          onChange={(event) => dispatch({ type: 'SET_PRIORITY', value: event.target.value })}
        >
          <option value="">All</option>
          {PRIORITIES.map((priority) => (
            <option key={priority} value={priority}>
              {priority}
            </option>
          ))}
        </select>
      </div>

      <div className={styles.field}>
        <label htmlFor="filter-sort">Sort</label>
        <select
          id="filter-sort"
          value={filters.sort}
          onChange={(event) => dispatch({ type: 'SET_SORT', value: event.target.value })}
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="priority">Most urgent first</option>
        </select>
      </div>

      <button type="button" className="secondary" onClick={() => dispatch({ type: 'RESET' })}>
        Clear
      </button>
    </form>
  )
}
