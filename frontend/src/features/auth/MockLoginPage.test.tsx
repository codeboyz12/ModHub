import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import {
  RouterProvider,
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
} from '@tanstack/react-router'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { server } from '../../mocks/server.ts'
import { MockLoginPage } from './MockLoginPage.tsx'
import { sanitizeRedirectTo } from './redirect.ts'

async function renderLoginPage(redirectTo?: string) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })

  const rootRoute = createRootRoute()
  const loginRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: '/login/mock',
    component: () => <MockLoginPage redirectTo={redirectTo} />,
  })
  const homeRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: '/',
    component: () => <div>หน้าหลัก</div>,
  })
  const wishlistRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: '/wishlist',
    component: () => <div>รายการที่สนใจ</div>,
  })

  const router = createRouter({
    routeTree: rootRoute.addChildren([loginRoute, homeRoute, wishlistRoute]),
    history: createMemoryHistory({ initialEntries: ['/login/mock'] }),
  })
  await router.load()

  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )

  return { queryClient, router }
}

describe('sanitizeRedirectTo', () => {
  it.each([
    ['/wishlist', '/wishlist'],
    ['/courses/101?tab=reviews', '/courses/101?tab=reviews'],
    ['/', '/'],
    ['https://evil.example', '/'],
    ['http://evil.example/wishlist', '/'],
    ['//evil.example', '/'],
    ['/\\evil.example', '/'],
    ['/\t/evil.example', '/'],
    ['/\n/evil.example', '/'],
    ['/\r/evil.example', '/'],
    ['/wishlist\u0000', '/'],
    ['/wishlist\u007f', '/'],
    ['javascript:alert(1)', '/'],
    ['', '/'],
    [undefined, '/'],
    [`/${'a'.repeat(2048)}`, '/'],
  ])('sanitizes %s to %s', (input, expected) => {
    expect(sanitizeRedirectTo(input)).toBe(expected)
  })
})

describe('MockLoginPage (SCRUM-16 R13)', () => {
  afterEach(() => {
    window.sessionStorage.clear()
  })

  it('shows the welcome screen without password inputs before opening the account picker', async () => {
    await renderLoginPage()

    expect(screen.getByRole('heading', { name: /ModHub/i })).toBeInTheDocument()
    expect(screen.getByText('KMUTT ELECTIVE PLANNER')).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'เข้าสู่ระบบด้วยบัญชี KMUTT' }),
    ).toBeInTheDocument()

    expect(screen.queryByText('เลือกบัญชีทดสอบ')).not.toBeInTheDocument()
    expect(screen.queryByText('student1')).not.toBeInTheDocument()
    expect(document.querySelector('input[type="password"]')).toBeNull()
  })

  it('fetches and lists mock accounts after clicking the login button', async () => {
    await renderLoginPage()

    fireEvent.click(
      screen.getByRole('button', { name: 'เข้าสู่ระบบด้วยบัญชี KMUTT' }),
    )

    expect(await screen.findByText('เลือกบัญชีทดสอบ')).toBeInTheDocument()
    expect(await screen.findByText('student1')).toBeInTheDocument()
    expect(screen.getByText('student2')).toBeInTheDocument()
    expect(screen.getByText('instructor1')).toBeInTheDocument()
    expect(screen.getByText('admin1')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'ย้อนกลับ' }))
    expect(
      screen.getByRole('button', { name: 'เข้าสู่ระบบด้วยบัญชี KMUTT' }),
    ).toBeInTheDocument()
  })

  it('signs in with the chosen account, clears the query cache, and navigates to redirect_to', async () => {
    let receivedAccountId: string | null = null

    server.use(
      http.post('*/api/auth/mock/login', async ({ request }) => {
        const body = (await request.json()) as { account_id?: string }
        receivedAccountId = body.account_id ?? null
        return HttpResponse.json({
          id: 'mock-student-0001',
          name: 'สมชาย ทดสอบ',
          role: 'student',
        })
      }),
    )

    const { queryClient, router } = await renderLoginPage('/wishlist')
    const clearSpy = vi.spyOn(queryClient, 'clear')

    fireEvent.click(
      screen.getByRole('button', { name: 'เข้าสู่ระบบด้วยบัญชี KMUTT' }),
    )
    fireEvent.click(await screen.findByRole('button', { name: /student1/ }))

    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/wishlist')
    })
    expect(receivedAccountId).toBe('student1')
    expect(clearSpy).toHaveBeenCalledTimes(1)
    expect(screen.getByText('รายการที่สนใจ')).toBeInTheDocument()
  })

  it.each(['https://evil.example', '//evil.example', '/\\evil.example'])(
    'rejects outside redirect_to %s and navigates to /',
    async (outsideUrl) => {
      const { router } = await renderLoginPage(outsideUrl)

      fireEvent.click(
        screen.getByRole('button', { name: 'เข้าสู่ระบบด้วยบัญชี KMUTT' }),
      )
      fireEvent.click(await screen.findByRole('button', { name: /instructor1/ }))

      await waitFor(() => {
        expect(router.state.location.pathname).toBe('/')
      })
      expect(screen.getByText('หน้าหลัก')).toBeInTheDocument()
    },
  )

  it('falls back to / when navigating to redirect_to throws after login', async () => {
    const { router } = await renderLoginPage('/wishlist')
    const originalNavigate = router.navigate.bind(router)
    const navigateSpy = vi
      .spyOn(router, 'navigate')
      .mockImplementationOnce(() =>
        Promise.reject(new DOMException('blocked', 'SecurityError')),
      )
      .mockImplementation((options) => originalNavigate(options))

    fireEvent.click(
      screen.getByRole('button', { name: 'เข้าสู่ระบบด้วยบัญชี KMUTT' }),
    )
    fireEvent.click(await screen.findByRole('button', { name: /student1/ }))

    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/')
    })
    expect(navigateSpy).toHaveBeenCalledTimes(2)
    expect(screen.getByText('หน้าหลัก')).toBeInTheDocument()
  })

  it('displays an alert when mock login fails with 401 unknown_account', async () => {
    server.use(
      http.post('*/api/auth/mock/login', () =>
        HttpResponse.json(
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
        ),
      ),
    )

    const { router } = await renderLoginPage('/wishlist')

    fireEvent.click(
      screen.getByRole('button', { name: 'เข้าสู่ระบบด้วยบัญชี KMUTT' }),
    )
    fireEvent.click(await screen.findByRole('button', { name: /admin1/ }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Unknown test account.',
    )
    expect(router.state.location.pathname).toBe('/login/mock')
  })

  it('displays an alert when loading mock accounts fails', async () => {
    server.use(
      http.get('*/api/auth/mock/accounts', () =>
        HttpResponse.json(
          {
            type: 'about:blank',
            title: 'Internal Server Error',
            status: 500,
            detail: 'Server error.',
            instance: '/api/auth/mock/accounts',
            code: 'internal_error',
          },
          {
            status: 500,
            headers: { 'Content-Type': 'application/problem+json' },
          },
        ),
      ),
    )

    await renderLoginPage()
    fireEvent.click(
      screen.getByRole('button', { name: 'เข้าสู่ระบบด้วยบัญชี KMUTT' }),
    )

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'ไม่สามารถโหลดรายชื่อบัญชีทดสอบได้',
    )
  })
})
