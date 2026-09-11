import React, { createContext, useContext, useState, useEffect } from 'react';

const AuthContext = createContext(null);

const AUTH_KEY = 'blueprintiq_auth_session';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const stored = localStorage.getItem(AUTH_KEY) || sessionStorage.getItem(AUTH_KEY);
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });

  const [loading, setLoading] = useState(false);

  const login = async (email, password, rememberMe = true) => {
    setLoading(true);
    
    // Simulate realistic async network response
    await new Promise((resolve) => setTimeout(resolve, 600));

    const normalizedEmail = (email || '').trim().toLowerCase();
    const normalizedPassword = (password || '').trim();

    // Check credentials (supports blueprintiqadmin / admin username)
    if (
      (normalizedEmail === 'blueprintiqadmin' || normalizedEmail === 'admin' || normalizedEmail === 'admin@blueprintiq.io') &&
      normalizedPassword === 'blueprintiqadmin'
    ) {
      const userData = {
        id: 'usr_admin_001',
        email: normalizedEmail,
        name: 'Data Architecture Lead',
        role: 'Enterprise Administrator',
        token: 'bp_session_token_' + Date.now(),
        lastLogin: new Date().toISOString()
      };

      if (rememberMe) {
        localStorage.setItem(AUTH_KEY, JSON.stringify(userData));
        sessionStorage.removeItem(AUTH_KEY);
      } else {
        sessionStorage.setItem(AUTH_KEY, JSON.stringify(userData));
        localStorage.removeItem(AUTH_KEY);
      }

      setUser(userData);
      setLoading(false);
      return { success: true, user: userData };
    } else {
      setLoading(false);
      return {
        success: false,
        error: 'Invalid credentials. Please verify your email and password.'
      };
    }
  };

  const logout = () => {
    localStorage.removeItem(AUTH_KEY);
    sessionStorage.removeItem(AUTH_KEY);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        loading,
        login,
        logout
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
