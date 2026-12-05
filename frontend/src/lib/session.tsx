'use client';

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

const API_ROOT = (process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api/v1').replace(/\/$/, '');
const API_URL = API_ROOT.endsWith('/api/v1') ? API_ROOT : `${API_ROOT}/api/v1`;
type User = { id: number; email: string; full_name: string; role: 'OWNER' | 'STAFF'; store_id: number; store_name: string; store_slug: string | null };
type SessionValue = { token: string | null; user: User | null; ready: boolean; login: (email: string, password: string) => Promise<void>; logout: () => void };
const SessionContext = createContext<SessionValue | null>(null);

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  const clear = useCallback(() => {
    localStorage.removeItem('vyaparflow_token');
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    let active = true;
    queueMicrotask(() => {
      if (!active) return;
      const stored = localStorage.getItem('vyaparflow_token');
      if (!stored) {
        setReady(true);
        return;
      }
      setToken(stored);
      fetch(`${API_URL}/auth/me`, { headers: { Authorization: `Bearer ${stored}` } })
        .then(async (response) => {
          if (!response.ok) throw new Error('Session expired');
          setUser(await response.json());
        })
        .catch(() => { if (active) clear(); })
        .finally(() => { if (active) setReady(true); });
    });
    return () => { active = false; };
  }, [clear]);

  const login = useCallback(async (email: string, password: string) => {
    const response = await fetch(`${API_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ username: email, password }),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail ?? 'Could not sign in');
    localStorage.setItem('vyaparflow_token', body.access_token);
    setToken(body.access_token);
    const meResponse = await fetch(`${API_URL}/auth/me`, { headers: { Authorization: `Bearer ${body.access_token}` } });
    if (!meResponse.ok) {
      clear();
      throw new Error('Could not load the account profile');
    }
    setUser(await meResponse.json());
    setReady(true);
  }, [clear]);

  const value = useMemo(() => ({ token, user, ready, login, logout: clear }), [token, user, ready, login, clear]);
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const value = useContext(SessionContext);
  if (!value) throw new Error('useSession must be used within SessionProvider');
  return value;
}

export { API_URL };
