/**
 * Protected Route Component
 * Handles authentication and authorization checks
 */

import { Navigate } from 'react-router-dom';
import { useStore } from '@/store/useStore';
import { ReactNode } from 'react';

interface ProtectedRouteProps {
  children: ReactNode;
  requireAdmin?: boolean;
}

export default function ProtectedRoute({ children, requireAdmin = false }: ProtectedRouteProps) {
  const { isAuthenticated, user } = useStore();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (requireAdmin && !user?.is_admin) {
    return <Navigate to="/chat" replace />;
  }

  return <>{children}</>;
}
