import { createContext, useCallback, useEffect, useState } from 'react';
import { authService } from '../services/authService';

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const stored = localStorage.getItem('dociq_user');
    try {
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('dociq_token'));
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('dociq_token')));

  const persistAuth = useCallback((accessToken, userData) => {
    localStorage.setItem('dociq_token', accessToken);
    localStorage.setItem('dociq_user', JSON.stringify(userData));
    setToken(accessToken);
    setUser(userData);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('dociq_token');
    localStorage.removeItem('dociq_user');
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    let active = true;
    const verifyToken = async () => {
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const me = await authService.getMe();
        if (active) {
          setUser(me);
          localStorage.setItem('dociq_user', JSON.stringify(me));
        }
      } catch {
        if (active) {
          logout();
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };
    verifyToken();
    return () => {
      active = false;
    };
  }, [token, logout]);

  const login = async (credentials) => {
    const data = await authService.login(credentials);
    persistAuth(data.access_token, data.user);
    return data.user;
  };

  const register = async (details) => {
    const data = await authService.register(details);
    persistAuth(data.access_token, data.user);
    return data.user;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
