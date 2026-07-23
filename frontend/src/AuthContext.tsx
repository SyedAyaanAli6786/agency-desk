import React, { createContext, useContext, useState, useEffect } from 'react';
import { authAPI } from './api';

type AuthContextType = {
  token: string | null;
  tenantId: string | null;
  role: string | null;
  tenants: any[];
  login: (token: string) => void;
  selectTenant: (tenantId: string, role: string) => void;
  logout: () => void;
  isLoading: boolean;
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
  const [tenantId, setTenantId] = useState<string | null>(localStorage.getItem('tenantId'));
  const [role, setRole] = useState<string | null>(localStorage.getItem('role'));
  const [tenants, setTenants] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchTenants = async () => {
      if (token) {
        try {
          const data = await authAPI.getTenants();
          setTenants(data);
          
          // Verify current tenant still valid, if not clear it
          if (tenantId && !data.find((t: any) => t.tenant_id === tenantId)) {
             setTenantId(null);
             setRole(null);
             localStorage.removeItem('tenantId');
             localStorage.removeItem('role');
          }
        } catch (error) {
          console.error("Failed to fetch tenants", error);
          logout();
        }
      }
      setIsLoading(false);
    };
    fetchTenants();
  }, [token]);

  const login = (newToken: string) => {
    localStorage.setItem('token', newToken);
    setToken(newToken);
  };

  const selectTenant = (newTenantId: string, newRole: string) => {
    localStorage.setItem('tenantId', newTenantId);
    localStorage.setItem('role', newRole);
    setTenantId(newTenantId);
    setRole(newRole);
  };

  const logout = () => {
    localStorage.clear();
    setToken(null);
    setTenantId(null);
    setRole(null);
    setTenants([]);
  };

  return (
    <AuthContext.Provider value={{ token, tenantId, role, tenants, login, selectTenant, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
