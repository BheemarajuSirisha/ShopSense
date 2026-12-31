import React, { useState, useEffect } from 'react';
import { AuthContext } from './authContextDef';
import { authApi } from '../api';
import { DEMO_USERS } from './demoUsers';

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

  const normalizeUserData = (rawUser, token) => {
    const role = (rawUser.role || 'customer').toLowerCase();
    const initials = (rawUser.name || 'User')
      .split(' ')
      .map((w) => w[0])
      .join('')
      .toUpperCase()
      .slice(0, 2);

    return {
      id: rawUser.user_id || rawUser.id || 1,
      name: rawUser.name || 'User',
      email: rawUser.email,
      role: role === 'admin' ? 'Platform Administrator' : (role === 'vendor' ? 'Merchant Partner' : 'Customer'),
      tokenRole: role,
      vendor_id: rawUser.vendor_id || null,
      customer_id: rawUser.customer_id || null,
      vendor_status: rawUser.vendor_status || (role === 'vendor' ? 'approved' : null),
      avatar: initials || 'US',
    };
  };

  const login = async (email, password, presetKey = null, expectedRole = null) => {
    setLoading(true);

    try {
      if (presetKey && !email) {
        throw new Error('Use demo preset');
      }
      // 1. Direct API Login
      const res = await authApi.login({
        email: (email || '').trim(),
        password: password,
        ...(expectedRole ? { expected_role: expectedRole } : {}),
      });

      const token = res.access_token;
      const rawUser = res.user;
      const normalized = normalizeUserData(rawUser, token);

      if (expectedRole && normalized.tokenRole !== expectedRole) {
        throw new Error(`Access denied: ${normalized.tokenRole} account cannot sign in from the ${expectedRole} tab.`);
      }

      sessionStorage.setItem('shopsense_jwt_token', token);
      sessionStorage.setItem('shopsense_auth_user', JSON.stringify(normalized));
      localStorage.setItem('shopsense_jwt_token', token);
      localStorage.setItem('shopsense_auth_user', JSON.stringify(normalized));

      setUser(normalized);
      setLoading(false);
      return normalized;
    } catch (err) {
      // 2. Demo User Fallback for Header preset switcher
      if (presetKey && DEMO_USERS[presetKey]) {
        try {
          const tokensRes = await authApi.getDemoTokens().catch(() => null);
          let token = `demo-${presetKey}-token`;
          let rawUser = DEMO_USERS[presetKey];

          if (tokensRes && tokensRes[presetKey]) {
            token = tokensRes[presetKey].access_token || tokensRes[presetKey].token || token;
            rawUser = tokensRes[presetKey].user || rawUser;
          }

          const normalized = normalizeUserData(rawUser, token);
          sessionStorage.setItem('shopsense_jwt_token', token);
          sessionStorage.setItem('shopsense_auth_user', JSON.stringify(normalized));
          localStorage.setItem('shopsense_jwt_token', token);
          localStorage.setItem('shopsense_auth_user', JSON.stringify(normalized));

          setUser(normalized);
          setLoading(false);
          return normalized;
        } catch {
          // Fall through to error throw
        }
      }

      setLoading(false);
      throw err;
    }
  };

  const registerVendor = async (data) => {
    setLoading(true);
    try {
      const res = await authApi.registerVendor(data);
      setLoading(false);
      return res;
    } catch (err) {
      setLoading(false);
      throw err;
    }
  };

  const registerCustomer = async (data) => {
    setLoading(true);
    try {
      const res = await authApi.registerCustomer(data);
      if (res.access_token && res.user) {
        const normalized = normalizeUserData(res.user, res.access_token);
        sessionStorage.setItem('shopsense_jwt_token', res.access_token);
        sessionStorage.setItem('shopsense_auth_user', JSON.stringify(normalized));
        localStorage.setItem('shopsense_jwt_token', res.access_token);
        localStorage.setItem('shopsense_auth_user', JSON.stringify(normalized));
        setUser(normalized);
      }
      setLoading(false);
      return res;
    } catch (err) {
      setLoading(false);
      throw err;
    }
  };

  const logout = () => {
    setUser(null);
    sessionStorage.removeItem('shopsense_auth_user');
    sessionStorage.removeItem('shopsense_jwt_token');
    localStorage.removeItem('shopsense_auth_user');
    localStorage.removeItem('shopsense_jwt_token');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        loading,
        login,
        registerVendor,
        registerCustomer,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
