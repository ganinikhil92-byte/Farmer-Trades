// Compatibility shim so migrated admin pages importing `../../context/AuthContext`
// bind directly to AdminAuthContext without touching farmer/buyer logic.
export {
  AdminAuthProvider as AuthProvider,
  useAdminAuth as useAuth,
  type AuthUser,
  type UserRole,
  type UserStatus,
} from './AdminAuthContext';
