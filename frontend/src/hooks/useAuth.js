import { useContext } from 'react'
import { AuthContext } from '../context/authContext'

// Read the logged-in user from any component: const { user, logout } = useAuth()
export function useAuth() {
  const value = useContext(AuthContext)
  if (value === null) {
    throw new Error('useAuth must be used inside <AuthProvider>')
  }
  return value
}
