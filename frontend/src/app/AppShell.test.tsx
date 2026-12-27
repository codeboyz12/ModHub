import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createMemoryHistory } from '@tanstack/react-router'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { afterEach, describe, expect, it } from 'vitest'
import { MOCK_USERS, createCurrentUserHandler } from '../features/auth/handlers.ts'
import { CURRENT_USER_QUERY_KEY, type CurrentUser } from '../features/auth/index.ts'
import { server } from '../mocks/server.ts'
import { createAppRouter } from './router.tsx'

async function renderAppShell(user: CurrentUser | null, path = '/search') {
  server.use(createCurrentUserHandler(user))

  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  })
  const history = createMemoryHistory({ initialEntries: [path] })
  const router = createAppRouter(history)
  await router.load()

  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )

  return {
    nav: screen.getByRole('navigation', { name: 'เมนูหลัก' }),
  }
}

function links(nav: HTMLElement) {
  return within(nav)
    .getAllByRole('link')
    .map((link) => [link.textContent, link.getAttribute('href')])
}

const PUBLIC_LINKS = [
  ['ค้นหาวิชา', '/search'],
  ['ตาราง', '/timetable'],
]

describe('AppShell', () => {
  afterEach(() => {
    window.sessionStorage.clear()
  })

  it('R8, R16: a visitor sees the logo, the login link, and public links only', async () => {
    const { nav } = await renderAppShell(null)

    const loginLink = await screen.findByRole('link', { name: 'เข้าสู่ระบบ' })
    expect(loginLink).toHaveAttribute('href', '/api/auth/login')
    expect(screen.queryByRole('button', { name: 'ออกจากระบบ' })).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'ModHub' })).toHaveAttribute('href', '/search')

    expect(links(nav)).toEqual(PUBLIC_LINKS)
  })

  it('hides both the logo and account controls while /auth/me is loading', async () => {
    let resolveMe!: () => void
    const pendingMe = new Promise<void>((resolve) => {
      resolveMe = resolve
    })
    server.use(
      http.get('*/api/auth/me', async () => {
        await pendingMe
        return HttpResponse.json(MOCK_USERS.student)
      }),
    )

    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })
    const router = createAppRouter(createMemoryHistory({ initialEntries: ['/search'] }))
    await router.load()

    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    )

    expect(screen.queryByRole('link', { name: 'ModHub' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()
    expect(screen.queryByText(MOCK_USERS.student.name)).not.toBeInTheDocument()

    resolveMe()
    expect(await screen.findByText(MOCK_USERS.student.name)).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'ModHub' })).not.toBeInTheDocument()
  })

  it('R6, R17: student sees student links, their name, and no logo', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.student)

    expect(await screen.findByText(MOCK_USERS.student.name)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'ออกจากระบบ' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'ModHub' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()

    expect(links(nav)).toEqual([
      ['หน้าหลัก', '/search'],
      ['ตาราง', '/timetable'],
      ['รีวิว', '/reviews'],
      ['Wishlist', '/wishlist'],
    ])
  })

  it('R7, R17: instructor sees instructor links, their name, no logo, no student link, and no course search', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.instructor)

    expect(await screen.findByText(MOCK_USERS.instructor.name)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'ออกจากระบบ' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'ModHub' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()

    expect(links(nav)).toEqual([
      ['หน้าหลัก', '/instructor/courses'],
      ['สถิติ', '/instructor/stats'],
      ['เพิ่มรายวิชา', '/instructor/courses/new'],
      ['การตอบกลับ', '/instructor/feedback'],
    ])
  })

  it('R15, R17: admin sees public links, their name, and no logo', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.admin)

    expect(await screen.findByText(MOCK_USERS.admin.name)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'ออกจากระบบ' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'ModHub' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()

    expect(links(nav)).toEqual(PUBLIC_LINKS)
  })

  it.each([
    ['student', '/search?q=graph&day=1', 'หน้าหลัก'],
    ['instructor', '/instructor/courses/new', 'เพิ่มรายวิชา'],
  ] as const)('marks only the current page for a %s at %s', async (role, path, label) => {
    const { nav } = await renderAppShell(MOCK_USERS[role], path)

    expect(await within(nav).findByRole('link', { name: label })).toHaveAttribute(
      'aria-current',
      'page',
    )
    expect(within(nav).getAllByRole('link', { current: 'page' })).toHaveLength(1)
  })

  it('SCRUM-16 R14: clicking logout returns to the public menu, login link, and reloads search results', async () => {
    window.sessionStorage.setItem('modhub_mock_account_id', 'student1')
    server.use(
      http.get('*/api/courses/search', () => {
        const isSignedIn =
          window.sessionStorage.getItem('modhub_mock_account_id') !== null
        return HttpResponse.json({
          items: [],
          total: isSignedIn ? 1 : 3,
          limit: 20,
          offset: 0,
        })
      }),
    )

    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    })
    const history = createMemoryHistory({ initialEntries: ['/search'] })
    const router = createAppRouter(history)
    await router.load()

    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    )

    const nav = screen.getByRole('navigation', { name: 'เมนูหลัก' })
    expect(await screen.findByText(MOCK_USERS.student.name)).toBeInTheDocument()
    expect(await screen.findByText('พบ 1 วิชา')).toBeInTheDocument()
    expect(links(nav)).toEqual([
      ['หน้าหลัก', '/search'],
      ['ตาราง', '/timetable'],
      ['รีวิว', '/reviews'],
      ['Wishlist', '/wishlist'],
    ])

    fireEvent.click(screen.getByRole('button', { name: 'ออกจากระบบ' }))

    expect(
      await screen.findByRole('link', { name: 'เข้าสู่ระบบ' }),
    ).toHaveAttribute('href', '/api/auth/login')
    expect(await screen.findByText('พบ 3 วิชา')).toBeInTheDocument()
    expect(screen.queryByText(MOCK_USERS.student.name)).not.toBeInTheDocument()
    expect(links(nav)).toEqual(PUBLIC_LINKS)
    expect(window.sessionStorage.getItem('modhub_mock_account_id')).toBeNull()
    expect(window.sessionStorage.getItem('modhub_mock_role')).toBeNull()
  })

  it('SCRUM-16 R14: keeps the user signed out when an in-flight /auth/me refetch is cancelled by logout', async () => {
    window.sessionStorage.setItem('modhub_mock_role', 'student')
    let callCount = 0
    let markSlowMeStarted!: () => void
    const slowMeStarted = new Promise<void>((resolve) => {
      markSlowMeStarted = resolve
    })
    let resolveSlowMe!: () => void
    const slowMe = new Promise<void>((resolve) => {
      resolveSlowMe = resolve
    })
    let markLogoutCalled!: () => void
    const logoutCalled = new Promise<void>((resolve) => {
      markLogoutCalled = resolve
    })

    server.use(
      http.get('*/api/auth/me', async () => {
        callCount += 1
        if (callCount > 1) {
          markSlowMeStarted()
          await slowMe
        }
        return HttpResponse.json(MOCK_USERS.student)
      }),
      http.post('*/api/auth/logout', () => {
        window.sessionStorage.removeItem('modhub_mock_role')
        markLogoutCalled()
        return new Response(null, { status: 204 })
      }),
    )

    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    })
    const history = createMemoryHistory({ initialEntries: ['/search'] })
    const router = createAppRouter(history)
    await router.load()

    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    )

    expect(await screen.findByText(MOCK_USERS.student.name)).toBeInTheDocument()

    // Start an in-flight /auth/me refetch and ensure the request has actually begun.
    const refetchPromise = queryClient.refetchQueries({
      queryKey: CURRENT_USER_QUERY_KEY,
    })
    await slowMeStarted

    fireEvent.click(screen.getByRole('button', { name: 'ออกจากระบบ' }))
    await logoutCalled

    // Let the slow /auth/me response arrive after logout returns so cancellation races with setQueryData(null).
    await new Promise((resolve) => setTimeout(resolve, 0))
    resolveSlowMe()
    await refetchPromise

    expect(
      await screen.findByRole('link', { name: 'เข้าสู่ระบบ' }),
    ).toBeInTheDocument()
    expect(screen.queryByText(MOCK_USERS.student.name)).not.toBeInTheDocument()
  })

  it('SCRUM-16 R14: redirects to /search when logging out from /wishlist', async () => {
    window.sessionStorage.setItem('modhub_mock_account_id', 'student1')
    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    })
    const history = createMemoryHistory({ initialEntries: ['/wishlist'] })
    const router = createAppRouter(history)
    await router.load()

    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    )

    expect(await screen.findByText(MOCK_USERS.student.name)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/wishlist')

    fireEvent.click(screen.getByRole('button', { name: 'ออกจากระบบ' }))

    expect(
      await screen.findByRole('link', { name: 'เข้าสู่ระบบ' }),
    ).toHaveAttribute('href', '/api/auth/login')
    expect(router.state.location.pathname).toBe('/search')
    expect(await screen.findByRole('main')).toHaveTextContent('ค้นหาวิชา')
    expect(links(screen.getByRole('navigation', { name: 'เมนูหลัก' }))).toEqual(
      PUBLIC_LINKS,
    )
    expect(window.sessionStorage.getItem('modhub_mock_account_id')).toBeNull()
  })
})
