import { Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { ProtectedRoute } from './components/ProtectedRoute'
import { useAuth } from './hooks/useAuth'
import { AdminReportsPage } from './pages/AdminReportsPage'
import { AgentDashboard } from './pages/AgentDashboard'
import { AgentLayout } from './pages/AgentLayout'
import { AgentQueuePage } from './pages/AgentQueuePage'
import { CategoriesPage } from './pages/CategoriesPage'
import { LoginPage } from './pages/LoginPage'
import { NewTicketPage } from './pages/NewTicketPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { TicketDetailPage } from './pages/TicketDetailPage'
import { TicketListPage } from './pages/TicketListPage'
import { homeFor } from './utils/roles'

// "/" sends each role to its own start page.
function Home() {
  const { user } = useAuth()
  return <Navigate to={homeFor(user)} replace />
}

// All routes of the app (requirements R1 and R2).
function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      {/* Everything below needs a logged-in user. */}
      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="tickets" element={<TicketListPage />} />
          <Route
            path="tickets/new"
            element={
              <ProtectedRoute roles={['employee']}>
                <NewTicketPage />
              </ProtectedRoute>
            }
          />
          {/* Route parameter: /tickets/5 gives id = "5" */}
          <Route path="tickets/:id" element={<TicketDetailPage />} />

          {/* Nested routes for the agent area */}
          <Route
            path="agent"
            element={
              <ProtectedRoute roles={['agent', 'admin']}>
                <AgentLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<AgentDashboard />} />
            <Route path="queue" element={<AgentQueuePage />} />
          </Route>

          <Route path="admin" element={<ProtectedRoute roles={['admin']} />}>
            <Route path="reports" element={<AdminReportsPage />} />
            <Route path="categories" element={<CategoriesPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}

export default App
