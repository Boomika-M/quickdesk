import { createContext } from 'react'

// Holds the logged-in user and token for the whole app (requirement R5).
// The value is filled in by AuthProvider; pages read it with useAuth().
export const AuthContext = createContext(null)
