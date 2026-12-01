import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { apiClient } from '../api/client';

export type AuthStatus = 'loading' | 'unconfigured' | 'unauthenticated' | 'authenticated' | 'unavailable';

interface AuthContextValue {
  status: AuthStatus;
  username: string | null;
  error: string | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  retry: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [username, setUsername] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [checkVersion, setCheckVersion] = useState(0);

  useEffect(() => {
    const handleSessionExpired = () => {
      setUsername(null);
      setStatus('unauthenticated');
      setError('Your local session expired. Please sign in again.');
    };
    window.addEventListener('smartscreen:session-expired', handleSessionExpired);
    return () => window.removeEventListener('smartscreen:session-expired', handleSessionExpired);
  }, []);

  useEffect(() => {
    let active = true;
    const initialize = async () => {
      setStatus('loading');
      setError(null);
      try {
        const authStatus = await apiClient.getAuthStatus();
        if (!active) return;
        if (!authStatus.configured) {
          setStatus('unconfigured');
          return;
        }
        try {
          const user = await apiClient.getCurrentUser();
          if (!active) return;
          setUsername(user.username);
          setStatus('authenticated');
        } catch {
          if (!active) return;
          setUsername(null);
          setStatus('unauthenticated');
        }
      } catch {
        if (!active) return;
        setStatus('unavailable');
        setError('The SmartScreen AI API could not be reached. Start the backend and retry.');
      }
    };
    void initialize();
    return () => { active = false; };
  }, [checkVersion]);

  const login = useCallback(async (loginUsername: string, password: string) => {
    setError(null);
    const result = await apiClient.login(loginUsername, password);
    setUsername(result.username);
    setStatus('authenticated');
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiClient.logout();
    } finally {
      apiClient.clearCsrfToken();
      setUsername(null);
      setStatus('unauthenticated');
    }
  }, []);

  const retry = useCallback(() => setCheckVersion((version) => version + 1), []);
  const value = useMemo(() => ({ status, username, error, login, logout, retry }), [status, username, error, login, logout, retry]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
}
