import { Link, Outlet, useNavigate } from '@tanstack/react-router'
import type { ReactNode } from 'react'
import modhubAntUrl from '../assets/modhub-ant.svg'
import { LogoutButton, useCurrentUser } from '../features/auth/index.ts'
import styles from './AppShell.module.css'
import { getMenuItems } from './menu.ts'

export interface AppShellProps {
  children?: ReactNode
}

export function AppShell({ children }: AppShellProps) {
  const navigate = useNavigate()
  const { data: user, isPending } = useCurrentUser()
  const menuItems = getMenuItems(isPending ? null : user?.role)

  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        <div className={styles.headerInner}>
          {isPending ? (
            <span className={styles.brandPlaceholder} aria-hidden="true" />
          ) : user ? (
            <span className={styles.userChip}>
              <span className={styles.avatar} aria-hidden="true">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9Zm0 2c-4.42 0-8 2.24-8 5v1h16v-1c0-2.76-3.58-5-8-5Z" />
                </svg>
              </span>
              <span className={styles.userName}>{user.name}</span>
            </span>
          ) : (
            <Link to="/search" className={styles.brand}>
              <span className={styles.wordmark}>
                <span className={styles.wordmarkMod}>Mod</span>
                <span className={styles.wordmarkHub}>Hub</span>
              </span>
              <img
                src={modhubAntUrl}
                alt=""
                width={30}
                height={18}
                className={styles.ant}
              />
            </Link>
          )}

          <nav className={styles.nav} aria-label="เมนูหลัก">
            {menuItems.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className={styles.navLink}
                activeOptions={{ exact: true, includeSearch: false }}
              >
                <span
                  className={styles.navIcon}
                  aria-hidden="true"
                  style={{
                    maskImage: `url("${item.iconUrl}")`,
                    WebkitMaskImage: `url("${item.iconUrl}")`,
                  }}
                />
                <span>{item.label}</span>
              </Link>
            ))}
          </nav>

          <div className={styles.account}>
            {!isPending &&
              (user ? (
                <LogoutButton onLoggedOut={() => void navigate({ to: '/search' })} />
              ) : (
                <a href="/api/auth/login" className={styles.loginLink}>
                  เข้าสู่ระบบ
                </a>
              ))}
          </div>
        </div>
      </header>

      <div className={styles.content}>
        {children ?? <Outlet />}
      </div>
    </div>
  )
}
