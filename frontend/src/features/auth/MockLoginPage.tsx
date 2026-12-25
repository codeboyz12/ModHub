import { useRouter } from '@tanstack/react-router'
import { useState } from 'react'
import modhubAntUrl from '../../assets/modhub-ant.svg'
import { ApiError } from '../../shared/api/index.ts'
import styles from './MockLoginPage.module.css'
import { sanitizeRedirectTo } from './redirect.ts'
import type { Role } from './useCurrentUser.ts'
import { useMockAccounts } from './useMockAccounts.ts'
import { useMockLogin } from './useMockLogin.ts'

const ROLE_LABELS: Record<Role, string> = {
  student: 'นักศึกษา',
  instructor: 'อาจารย์',
  admin: 'ผู้ดูแล',
}

export interface MockLoginPageProps {
  redirectTo?: string
}

export function MockLoginPage({ redirectTo }: MockLoginPageProps) {
  const router = useRouter()
  const [showPicker, setShowPicker] = useState(false)
  const accountsQuery = useMockAccounts(showPicker)
  const loginMutation = useMockLogin()

  const safeRedirectTo = sanitizeRedirectTo(redirectTo)

  async function handleSelectAccount(accountId: string) {
    try {
      await loginMutation.mutateAsync(accountId)
    } catch {
      // Mutation state displays the error message below.
      return
    }

    try {
      await router.navigate({ href: safeRedirectTo })
    } catch {
      await router.navigate({ to: '/' })
    }
  }

  const loginErrorMessage =
    loginMutation.error instanceof ApiError
      ? loginMutation.error.problem.detail ?? 'เข้าสู่ระบบไม่สำเร็จ'
      : loginMutation.isError
        ? 'เข้าสู่ระบบไม่สำเร็จ'
        : null

  return (
    <main className={styles.page}>
      <div className={styles.hero}>
        <div className={styles.brandLockup}>
          <img
            src={modhubAntUrl}
            alt=""
            width={88}
            height={53}
            className={styles.ant}
          />
          <h1 className={styles.wordmark}>
            <span className={styles.wordmarkMod}>Mod</span>
            <span className={styles.wordmarkHub}>Hub</span>
          </h1>
        </div>
        <p className={styles.tagline}>KMUTT ELECTIVE PLANNER</p>
      </div>

      <div className={styles.actionArea}>
        {!showPicker ? (
          <button
            type="button"
            className={styles.primaryButton}
            onClick={() => setShowPicker(true)}
          >
            เข้าสู่ระบบด้วยบัญชี KMUTT
          </button>
        ) : (
          <section className={styles.pickerCard} aria-labelledby="mock-login-title">
            <div className={styles.pickerHeader}>
              <h2 id="mock-login-title" className={styles.pickerTitle}>
                เลือกบัญชีทดสอบ
              </h2>
              <button
                type="button"
                className={styles.backButton}
                onClick={() => {
                  loginMutation.reset()
                  setShowPicker(false)
                }}
              >
                ย้อนกลับ
              </button>
            </div>

            {accountsQuery.isPending && (
              <p className={styles.statusText}>กำลังโหลดบัญชีทดสอบ...</p>
            )}

            {accountsQuery.isError && (
              <p className={styles.errorText} role="alert">
                ไม่สามารถโหลดรายชื่อบัญชีทดสอบได้
              </p>
            )}

            {accountsQuery.data && (
              <ul className={styles.accountList}>
                {accountsQuery.data.map((account) => (
                  <li key={account.account_id}>
                    <button
                      type="button"
                      className={styles.accountButton}
                      disabled={loginMutation.isPending}
                      onClick={() => void handleSelectAccount(account.account_id)}
                    >
                      <span className={styles.accountInfo}>
                        <span className={styles.accountName}>{account.name}</span>
                        <span className={styles.accountId}>{account.account_id}</span>
                      </span>
                      <span className={styles.roleBadge}>
                        {ROLE_LABELS[account.role]}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}

            {loginErrorMessage && (
              <p className={styles.errorText} role="alert">
                {loginErrorMessage}
              </p>
            )}
          </section>
        )}
      </div>
    </main>
  )
}
