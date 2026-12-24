import { HttpResponse, http } from 'msw'
import type { CurrentUser, Role } from './useCurrentUser.ts'

const MOCK_ROLE_STORAGE_KEY = 'modhub_mock_role'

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
    return null
  }
  if (isRole(param)) {
    window.sessionStorage.setItem(MOCK_ROLE_STORAGE_KEY, param)
    return MOCK_USERS[param]
  }

  const saved = window.sessionStorage.getItem(MOCK_ROLE_STORAGE_KEY)
  return isRole(saved) ? MOCK_USERS[saved] : null
}

export function createCurrentUserHandler(user: CurrentUser | null) {
  return http.get('*/api/auth/me', () => {
    if (!user) {
      return HttpResponse.json(
        {
          type: 'about:blank',
          title: 'Unauthorized',
          status: 401,
          detail: 'Authentication required.',
          instance: '/api/auth/me',
          code: 'not_authenticated',
        },
        {
          status: 401,
          headers: { 'Content-Type': 'application/problem+json' },
        },
      )
    }
    return HttpResponse.json(user)
  })
}

export const authHandlers = [
  http.get('*/api/auth/me', () => {
    const user = resolveMockUser()
    if (!user) {
      return HttpResponse.json(
        {
          type: 'about:blank',
          title: 'Unauthorized',
          status: 401,
          detail: 'Authentication required.',
          instance: '/api/auth/me',
          code: 'not_authenticated',
        },
        {
          status: 401,
          headers: { 'Content-Type': 'application/problem+json' },
        },
      )
    }
    return HttpResponse.json(user)
  }),

  http.post('*/api/auth/logout', () => {
    if (typeof window !== 'undefined') {
      window.sessionStorage.removeItem(MOCK_ROLE_STORAGE_KEY)
      // Once PR #35 (SCRUM-16/T6) merges into main, also clear its mock account key here.
    }
    return new Response(null, { status: 204 })
  }),
]
