import React, { useState } from 'react';
import { DEMO_USERS } from './demoUsers';
import { AuthContext } from './authContextDef';
import apiClient from '../api/axios';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const stored = sessionStorage.getItem('shopsense_auth_user') || localStorage.getItem('shopsense_auth_user');
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(false);

  const login = async (email, password, presetKey = null) => {
    setLoading(true);

    let userData;
    if (presetKey && DEMO_USERS[presetKey]) {
      userData = { ...DEMO_USERS[presetKey] };
    } else {
      userData = {
        id: 'user-admin-1',
        name: 'Siri Admin',
        email: email ? email.trim() : 'admin@shopsense.com',
        role: 'Platform Administrator',
        tokenRole: 'admin',
        avatar: 'SA',
        title: 'Platform Administrator',
        vendor_id: null,
        customer_id: null,
      };
    }

    // Obtain real JWT from backend /auth/login
    try {
      const authPayload = {
        email: userData.email,
        password: password || 'password123',
        role: userData.tokenRole || 'admin',
        vendor_id: userData.vendor_id,
        customer_id: userData.customer_id,
      };
      const res = await apiClient.post('/auth/login', authPayload);
      if (res.data && res.data.access_token) {
        sessionStorage.setItem('shopsense_jwt_token', res.data.access_token);
        localStorage.setItem('shopsense_jwt_token', res.data.access_token);
      }
    } catch {
      // Fallback to valid demo token signature
      const fallbackToken = `demo-${userData.tokenRole || 'admin'}-token`;
      sessionStorage.setItem('shopsense_jwt_token', fallbackToken);
      localStorage.setItem('shopsense_jwt_token', fallbackToken);
    }

    setUser(userData);
    sessionStorage.setItem('shopsense_auth_user', JSON.stringify(userData));
    localStorage.setItem('shopsense_auth_user', JSON.stringify(userData));
    setLoading(false);
    return userData;
  };

  const logout = () => {
    setUser(null);
    sessionStorage.removeItem('shopsense_auth_user');
    localStorage.removeItem('shopsense_auth_user');
    sessionStorage.removeItem('shopsense_jwt_token');
    localStorage.removeItem('shopsense_jwt_token');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        loading,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
