import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { Loading } from './StateMessage'

// Shows the page only to logged-in users with an allowed role (requirement R2).
// The server checks roles again on every request; this only keeps people away
// from pages they cannot use.
//   <Route element={<ProtectedRoute roles={['admin']} />}> ... </Route>
export function ProtectedRoute({ roles, children }) {
  const { user, checking } = useAuth()
  const location = useLocation()

  if (checking) {
    return <Loading text="Checking your login..." />
  }
  if (!user) {
    // Remember where the user wanted to go, so login can send them back.
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/" replace />
  }
  return children ?? <Outlet />
}
