import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import api, { ADMIN_TOKEN_KEY, ADMIN_USER_KEY } from '../utils/api';

export type UserRole = 'admin' | 'farmer' | 'buyer';
export type UserStatus = 'Verified' | 'Pending' | 'Suspended';

export interface AuthUser {
  id?: number;
  name: string;
  email: string;
  role: UserRole;
  district?: string;
  taluk?: string;
  village?: string;
  pincode?: string;
  phone?: string;
  status: UserStatus;
  registeredAt: string;
  // Admin-specific RBAC metadata
  roleName?: string;
  roleDisplayName?: string;
  permissions?: string[];
  isSuperAdmin?: boolean;
  sessionId?: string;
}

export interface LoginResult {
  success: boolean;
  mfaRequired?: boolean;
  mfaEnrolled?: boolean;
  enrollmentRequired?: boolean;
  challengeToken?: string;
  adminPreview?: {
    email: string;
    name: string;
    roleName: string;
    roleDisplayName: string;
  };
  error?: string;
}

interface AdminAuthContextType {
  user: AuthUser | null;
  users: AuthUser[];
  loading: boolean;
  login: (email: string, password: string) => Promise<LoginResult>;
  completeMfaSession: (token: string, admin: any) => Promise<void>;
  logout: () => Promise<void>;
  hasPermission: (permission: string) => boolean;
  refreshSession: () => Promise<void>;
  refreshUsers: () => Promise<void>;
  getUsers: (role?: UserRole) => AuthUser[];
  updateUserStatus: (userIdOrEmail: string | number, status: UserStatus) => Promise<void>;
  updateUserDetails: (userIdOrEmail: string | number, details: Partial<AuthUser>) => Promise<void>;
  deleteUser: (userIdOrEmail: string | number) => Promise<void>;
}

const AdminAuthContext = createContext<AdminAuthContextType | undefined>(undefined);

function mapAdminSessionToUser(admin: any): AuthUser {
  return {
    id: admin.adminUserId,
    name: admin.name || 'Administrator',
    email: admin.email,
    role: 'admin',
    status: 'Verified',
    registeredAt: '',
    roleName: admin.roleName || 'admin',
    roleDisplayName: admin.roleDisplayName || 'Administrator',
    permissions: Array.isArray(admin.permissions) ? admin.permissions : [],
    isSuperAdmin: Boolean(admin.isSuperAdmin),
    sessionId: admin.sessionId,
  };
}

export function AdminAuthProvider({ children }: { children: ReactNode }) {
  // Never trust localStorage user state before backend /admin/auth/session verifies JWT + MFA
  const [user, setUser] = useState<AuthUser | null>(null);
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  const refreshUsers = useCallback(async () => {
    const token = localStorage.getItem(ADMIN_TOKEN_KEY);
    if (!token) return;
    try {
      const res = await api.get('/users');
      if (Array.isArray(res.data)) {
        setUsers(res.data);
      } else if (Array.isArray(res.data?.users)) {
        setUsers(res.data.users);
      }
    } catch (err) {
      console.error('[AdminAuth] Failed to load platform users:', err);
    }
  }, []);

  const refreshSession = useCallback(async () => {
    const token = localStorage.getItem(ADMIN_TOKEN_KEY);
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get('/admin/auth/session');
      if (res.data?.success && res.data?.admin) {
        const mapped = mapAdminSessionToUser(res.data.admin);
        setUser(mapped);
        localStorage.setItem(ADMIN_USER_KEY, JSON.stringify(mapped));
        await refreshUsers();
      } else {
        throw new Error('Invalid session');
      }
    } catch {
      localStorage.removeItem(ADMIN_TOKEN_KEY);
      localStorage.removeItem(ADMIN_USER_KEY);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [refreshUsers]);

  useEffect(() => {
    refreshSession();
  }, [refreshSession]);

  const completeMfaSession = useCallback(
    async (token: string, admin: any) => {
      localStorage.setItem(ADMIN_TOKEN_KEY, token);
      const mapped = mapAdminSessionToUser(admin);
      localStorage.setItem(ADMIN_USER_KEY, JSON.stringify(mapped));
      setUser(mapped);
      await refreshUsers();
    },
    [refreshUsers]
  );

  const login = async (email: string, password: string): Promise<LoginResult> => {
    // Clear any stale session before initiating a fresh credential login
    localStorage.removeItem(ADMIN_TOKEN_KEY);
    localStorage.removeItem(ADMIN_USER_KEY);
    setUser(null);
    setUsers([]);

    try {
      const res = await api.post('/admin/auth/login', {
        email: email.trim().toLowerCase(),
        password,
      });
      if (res.data?.success && res.data?.mfaRequired) {
        return {
          success: true,
          mfaRequired: true,
          mfaEnrolled: Boolean(res.data.mfaEnrolled),
          enrollmentRequired: Boolean(res.data.enrollmentRequired),
          challengeToken: res.data.challengeToken,
          adminPreview: res.data.admin,
        };
      }
      if (res.data?.success && res.data?.token && res.data?.admin) {
        const roleName = res.data.admin.roleName;
        if (roleName === 'super_admin' || roleName === 'admin') {
          return {
            success: false,
            error: 'MFA verification is mandatory for this administrator account.',
          };
        }
        await completeMfaSession(res.data.token, res.data.admin);
        return { success: true };
      }
      return { success: false, error: 'Authentication failed.' };
    } catch (err: any) {
      const detail = err?.response?.data?.detail || 'Invalid administrator credentials.';
      return { success: false, error: detail };
    }
  };

  const logout = async () => {
    try {
      if (localStorage.getItem(ADMIN_TOKEN_KEY)) {
        await api.post('/admin/auth/logout');
      }
    } catch {
      // Ignore network errors on logout
    } finally {
      localStorage.removeItem(ADMIN_TOKEN_KEY);
      localStorage.removeItem(ADMIN_USER_KEY);
      setUser(null);
      setUsers([]);
    }
  };

  const hasPermission = useCallback(
    (permission: string): boolean => {
      if (!user) return false;
      const perms = user.permissions || [];
      if (perms.includes('*') || user.isSuperAdmin) return true;
      if (perms.includes(permission)) return true;
      const resource = permission.split(':')[0];
      return perms.includes(`${resource}:*`);
    },
    [user]
  );

  const getUsers = useCallback(
    (role?: UserRole): AuthUser[] => {
      if (!role) return users;
      return users.filter((u) => u.role === role);
    },
    [users]
  );

  const updateUserStatus = async (userIdOrEmail: string | number, status: UserStatus) => {
    const target = users.find((u) => u.id === userIdOrEmail || u.email === userIdOrEmail);
    const id = target?.id ?? userIdOrEmail;
    await api.put(`/users/${id}/status`, { status });
    setUsers((prev) =>
      prev.map((u) => (u.id === id || u.email === userIdOrEmail ? { ...u, status } : u))
    );
  };

  const updateUserDetails = async (userIdOrEmail: string | number, details: Partial<AuthUser>) => {
    const target = users.find((u) => u.id === userIdOrEmail || u.email === userIdOrEmail);
    const id = target?.id ?? userIdOrEmail;
    await api.put(`/users/${id}`, details);
    setUsers((prev) =>
      prev.map((u) => (u.id === id || u.email === userIdOrEmail ? { ...u, ...details } : u))
    );
  };

  const deleteUser = async (userIdOrEmail: string | number) => {
    const target = users.find((u) => u.id === userIdOrEmail || u.email === userIdOrEmail);
    const id = target?.id ?? userIdOrEmail;
    await api.delete(`/users/${id}`);
    setUsers((prev) => prev.filter((u) => u.id !== id && u.email !== userIdOrEmail));
  };

  return (
    <AdminAuthContext.Provider
      value={{
        user,
        users,
        loading,
        login,
        completeMfaSession,
        logout,
        hasPermission,
        refreshSession,
        refreshUsers,
        getUsers,
        updateUserStatus,
        updateUserDetails,
        deleteUser,
      }}
    >
      {children}
    </AdminAuthContext.Provider>
  );
}

export function useAdminAuth() {
  const ctx = useContext(AdminAuthContext);
  if (!ctx) {
    throw new Error('useAdminAuth must be used within an AdminAuthProvider');
  }
  return ctx;
}
