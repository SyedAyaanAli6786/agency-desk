import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './AuthContext';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import ProjectBoard from './pages/ProjectBoard';

function ProtectedRoute({ children, allowedRoles }: { children: React.ReactNode, allowedRoles?: string[] }) {
  const { token, tenantId, role, isLoading } = useAuth();
  
  if (isLoading) return <div className="min-h-screen flex items-center justify-center text-white">Loading...</div>;
  if (!token) return <Navigate to="/login" />;
  if (token && !tenantId) return <Navigate to="/login" />; // Needs to select tenant
  
  if (allowedRoles && role && !allowedRoles.includes(role)) {
    return <Navigate to="/" />; // Redirect if not authorized
  }

  return <>{children}</>;
}

export default function App() {
  const { token, tenantId } = useAuth();

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={token && tenantId ? <Navigate to="/" /> : <Login />} />
        
        <Route path="/" element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        } />
        
        <Route path="/projects/:id" element={
          <ProtectedRoute>
            <ProjectBoard />
          </ProtectedRoute>
        } />
      </Routes>
    </BrowserRouter>
  );
}
