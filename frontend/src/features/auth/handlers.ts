import { HttpResponse, http } from 'msw'
import { sanitizeRedirectTo } from './redirect.ts'
import type { CurrentUser, Role } from './useCurrentUser.ts'
import type { MockAccount } from './useMockAccounts.ts'

const MOCK_ROLE_STORAGE_KEY = 'modhub_mock_role'
const MOCK_ACCOUNT_STORAGE_KEY = 'modhub_mock_account_id'

export const MOCK_USERS: Record<Role, CurrentUser> = {
  student: {
    id: 'mock-student-0001',
    name: 'สมชาย ทดสอบ',
    role: 'student',
  },
  instructor: {
    id: 'mock-instructor-0001',
    name: 'อ.วิภา ทดสอบ',
    role: 'instructor',
  },
  admin: {
    id: 'mock-admin-0001',
    name: 'ผู้ดูแล ทดสอบ',
    role: 'admin',
  },
}

// Invented test accounts matching SCRUM-16 design §4 (no real student data, no programme returned).
export const MOCK_ACCOUNTS: readonly MockAccount[] = [
  { account_id: 'student1', name: 'สมชาย ทดสอบ', role: 'student' },
  { account_id: 'student2', name: 'สุดา ตัวอย่าง', role: 'student' },
  { account_id: 'instructor1', name: 'อ.วิภา ทดสอบ', role: 'instructor' },
  { account_id: 'admin1', name: 'ผู้ดูแล ทดสอบ', role: 'admin' },
]

const MOCK_ACCOUNT_USERS: Record<string, CurrentUser> = {
  student1: MOCK_USERS.student,
  student2: {
    id: 'mock-student-0002',
    name: 'สุดา ตัวอย่าง',
    role: 'student',
  },
  instructor1: MOCK_USERS.instructor,
  admin1: MOCK_USERS.admin,
}

function isRole(value: string | null): value is Role {
  return value === 'student' || value === 'instructor' || value === 'admin'
}

function resolveMockUser(): CurrentUser | null {
  if (typeof window === 'undefined') {
    return null
  }

  const param = new URLSearchParams(window.location.search).get('mock_role')
  if (param === 'anonymous') {
    window.sessionStorage.removeItem(MOCK_ROLE_STORAGE_KEY)
    window.sessionStorage.removeItem(MOCK_ACCOUNT_STORAGE_KEY)
    return null
  }
  if (isRole(param)) {
    window.sessionStorage.removeItem(MOCK_ACCOUNT_STORAGE_KEY)
    window.sessionStorage.setItem(MOCK_ROLE_STORAGE_KEY, param)
    return MOCK_USERS[param]
  }

  const savedAccountId = window.sessionStorage.getItem(MOCK_ACCOUNT_STORAGE_KEY)
  if (savedAccountId && savedAccountId in MOCK_ACCOUNT_USERS) {
    return MOCK_ACCOUNT_USERS[savedAccountId]
  }

  const saved = window.sessionStorage.getItem(MOCK_ROLE_STORAGE_KEY)
  return isRole(saved) ? MOCK_USERS[saved] : null
}

function unauthorizedProblem(instance: string) {
  return HttpResponse.json(
    {
      type: 'about:blank',
      title: 'Unauthorized',
      status: 401,
      detail: 'Authentication required.',
      instance,
      code: 'not_authenticated',
    },
    {
      status: 401,
      headers: { 'Content-Type': 'application/problem+json' },
    },
  )
}

export function createCurrentUserHandler(user: CurrentUser | null) {
  return http.get('*/api/auth/me', () => {
    if (!user) {
      return unauthorizedProblem('/api/auth/me')
    }
    return HttpResponse.json(user)
  })
}

export const authHandlers = [
  http.get('*/api/auth/me', () => {
    const user = resolveMockUser()
    if (!user) {
      return unauthorizedProblem('/api/auth/me')
    }
    return HttpResponse.json(user)
  }),

  http.get('*/api/auth/login', ({ request }) => {
    const url = new URL(request.url)
    const redirectTo = sanitizeRedirectTo(url.searchParams.get('redirect_to'))
    const target =
      redirectTo === '/'
        ? '/login/mock'
        : `/login/mock?redirect_to=${encodeURIComponent(redirectTo)}`
    return new Response(null, {
      status: 302,
      headers: { Location: target },
    })
  }),

  http.get('*/api/auth/mock/accounts', () =>
    HttpResponse.json({ items: [...MOCK_ACCOUNTS] }),
  ),

  http.post('*/api/auth/mock/login', async ({ request }) => {
    let body: { account_id?: unknown }
    try {
      body = (await request.json()) as { account_id?: unknown }
    } catch {
      body = {}
    }

    const accountId = typeof body.account_id === 'string' ? body.account_id.trim() : ''
    if (!accountId || accountId.length > 64) {
      return HttpResponse.json(
        {
          type: 'about:blank',
          title: 'Bad Request',
          status: 400,
          detail: 'One or more parameters are invalid.',
          instance: '/api/auth/mock/login',
          code: 'validation_error',
          invalid_params: [
            { name: 'account_id', in: 'body', reason: 'must be 1 to 64 characters' },
          ],
        },
        {
          status: 400,
          headers: { 'Content-Type': 'application/problem+json' },
        },
      )
    }

    const user = MOCK_ACCOUNT_USERS[accountId]
    if (!user) {
      return HttpResponse.json(
        {
          type: 'about:blank',
          title: 'Unauthorized',
          status: 401,
          detail: 'Unknown test account.',
          instance: '/api/auth/mock/login',
          code: 'unknown_account',
        },
        {
          status: 401,
          headers: { 'Content-Type': 'application/problem+json' },
        },
      )
    }

    if (typeof window !== 'undefined') {
      window.sessionStorage.setItem(MOCK_ACCOUNT_STORAGE_KEY, accountId)
      window.sessionStorage.removeItem(MOCK_ROLE_STORAGE_KEY)
    }

    return HttpResponse.json(user)
  }),

  http.post('*/api/auth/logout', () => {
    if (typeof window !== 'undefined') {
      window.sessionStorage.removeItem(MOCK_ROLE_STORAGE_KEY)
      window.sessionStorage.removeItem(MOCK_ACCOUNT_STORAGE_KEY)
    }
    return new Response(null, { status: 204 })
  }),
]
