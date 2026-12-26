import styles from './LogoutButton.module.css'
import { useLogout } from './useLogout.ts'

export interface LogoutButtonProps {
  className?: string
  onLoggedOut?: () => void
}

export function LogoutButton({ className, onLoggedOut }: LogoutButtonProps) {
  const logoutMutation = useLogout()

  async function handleLogout() {
    try {
      await logoutMutation.mutateAsync()
      onLoggedOut?.()
    } catch {
      // Error state is rendered inline below.
    }
  }

  return (
    <span className={styles.wrapper}>
      <button
        type="button"
        className={className ? `${styles.button} ${className}` : styles.button}
        disabled={logoutMutation.isPending}
        onClick={() => void handleLogout()}
      >
        <span className={styles.iconBox} aria-hidden="true">
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
            <polyline points="16 17 21 12 16 7" />
            <line x1="21" y1="12" x2="9" y2="12" />
          </svg>
        </span>
        <span className={styles.label}>ออกจากระบบ</span>
      </button>
      {logoutMutation.isError && (
        <span className={styles.errorText} role="alert">
          ออกจากระบบไม่สำเร็จ
        </span>
      )}
    </span>
  )
}
