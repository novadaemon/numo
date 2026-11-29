import { apiClient } from '@/services'
import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from 'react'

/**
 * - loading: checking whether the session cookie is valid
 * - authenticated: valid session
 * - unauthenticated: no session (or it expired), show the login
 * - disconnected: the backend could not be reached
 */
export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated' | 'disconnected'

interface AuthContextType {
  status: AuthStatus
  username: string | null
  isAuthenticated: boolean
  /** Throws on failure; errors carry the HTTP `status` (401 = invalid credentials) */
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

// Credentials used to be persisted in localStorage under this key; remove any leftovers
const LEGACY_STORAGE_KEY = 'NUMO_AUTH'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading')
  const [username, setUsername] = useState<string | null>(null)

  const handleUnauthorized = useCallback(() => {
    setUsername(null)
    setStatus('unauthenticated')
  }, [])

  // Check the session (HttpOnly cookie, not readable from JS) on mount
  useEffect(() => {
    try {
      localStorage.removeItem(LEGACY_STORAGE_KEY)
    } catch {
      // Storage unavailable: nothing to clean up
    }

    let cancelled = false
    apiClient
      .verifySession()
      .then((data) => {
        if (cancelled) return
        setUsername(data.username)
        setStatus('authenticated')
      })
      .catch((error: { status?: number }) => {
        if (cancelled) return
        setStatus(error?.status === 401 ? 'unauthenticated' : 'disconnected')
      })

    return () => {
      cancelled = true
    }
  }, [])

  // Any 401 from the API (e.g. expired session) sends the user back to the login
  useEffect(() => {
    apiClient.onUnauthorized(handleUnauthorized)
    return () => apiClient.onUnauthorized(null)
  }, [handleUnauthorized])

  const login = useCallback(async (newUsername: string, password: string) => {
    const data = await apiClient.login(newUsername, password)
    setUsername(data.username)
    setStatus('authenticated')
  }, [])

  const logout = useCallback(async () => {
    try {
      await apiClient.logout()
    } finally {
      handleUnauthorized()
    }
  }, [handleUnauthorized])

  const value: AuthContextType = {
    status,
    username,
    isAuthenticated: status === 'authenticated',
    login,
    logout,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
