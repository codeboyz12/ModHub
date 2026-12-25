import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createMemoryHistory } from '@tanstack/react-router'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { afterEach, describe, expect, it } from 'vitest'
import { MOCK_USERS, createCurrentUserHandler } from '../features/auth/handlers.ts'
import { CURRENT_USER_QUERY_KEY, type CurrentUser } from '../features/auth/index.ts'
import { server } from '../mocks/server.ts'
import { createAppRouter } from './router.tsx'

async function renderAppShell(user: CurrentUser | null) {
  server.use(createCurrentUserHandler(user))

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

  return {
    nav: screen.getByRole('navigation', { name: 'เมนูหลัก' }),
  }
}

describe('AppShell', () => {
  afterEach(() => {
    window.sessionStorage.clear()
  })

  it('R8: anonymous sees the login link and public links only', async () => {
    const { nav } = await renderAppShell(null)

    const loginLink = await screen.findByRole('link', { name: 'เข้าสู่ระบบ' })
    expect(loginLink).toHaveAttribute('href', '/api/auth/login')
    expect(screen.queryByRole('button', { name: 'ออกจากระบบ' })).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'ModHub' })).toHaveAttribute('href', '/search')

    expect(within(nav).getByRole('link', { name: 'ค้นหาวิชา' })).toHaveAttribute(
      'href',
      '/search',
    )
    expect(within(nav).queryByRole('link', { name: 'รายการที่สนใจ' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'ตารางเรียน' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'วิชาที่สอน' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'ผลตอบรับ' })).not.toBeInTheDocument()
  })

  it('R6: student sees student links and no instructor link', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.student)

    expect(await screen.findByText(MOCK_USERS.student.name)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'ออกจากระบบ' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'ModHub' })).toHaveAttribute('href', '/search')
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()

    expect(within(nav).getByRole('link', { name: 'ค้นหาวิชา' })).toHaveAttribute(
      'href',
      '/search',
    )
    expect(within(nav).getByRole('link', { name: 'รายการที่สนใจ' })).toHaveAttribute(
      'href',
      '/wishlist',
    )
    expect(within(nav).getByRole('link', { name: 'ตารางเรียน' })).toHaveAttribute(
      'href',
      '/timetable',
    )
    expect(within(nav).queryByRole('link', { name: 'วิชาที่สอน' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'ผลตอบรับ' })).not.toBeInTheDocument()
  })

  it('R7: instructor sees instructor links and no student link', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.instructor)

    expect(await screen.findByText(MOCK_USERS.instructor.name)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'ออกจากระบบ' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()

    expect(within(nav).getByRole('link', { name: 'ค้นหาวิชา' })).toHaveAttribute(
      'href',
      '/search',
    )
    expect(within(nav).getByRole('link', { name: 'วิชาที่สอน' })).toHaveAttribute(
      'href',
      '/instructor/courses',
    )
    expect(within(nav).getByRole('link', { name: 'ผลตอบรับ' })).toHaveAttribute(
      'href',
      '/instructor/feedback',
    )
    expect(within(nav).queryByRole('link', { name: 'รายการที่สนใจ' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'ตารางเรียน' })).not.toBeInTheDocument()
  })

  it('R15: admin sees public links only', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.admin)

    expect(await screen.findByText(MOCK_USERS.admin.name)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'ออกจากระบบ' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()

    expect(within(nav).getByRole('link', { name: 'ค้นหาวิชา' })).toHaveAttribute(
      'href',
      '/search',
    )
    expect(within(nav).queryByRole('link', { name: 'รายการที่สนใจ' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'ตารางเรียน' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'วิชาที่สอน' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'ผลตอบรับ' })).not.toBeInTheDocument()
  })

  it('SCRUM-16 R14: clicking logout returns to the public menu, login link, and reloads search results', async () => {
    window.sessionStorage.setItem('modhub_mock_role', 'student')
    server.use(
      http.get('*/api/courses/search', () => {
        const isSignedIn = window.sessionStorage.getItem('modhub_mock_role') !== null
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
    expect(within(nav).getByRole('link', { name: 'รายการที่สนใจ' })).toBeInTheDocument()
    expect(within(nav).getByRole('link', { name: 'ตารางเรียน' })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'ออกจากระบบ' }))

    expect(
      await screen.findByRole('link', { name: 'เข้าสู่ระบบ' }),
    ).toHaveAttribute('href', '/api/auth/login')
    expect(await screen.findByText('พบ 3 วิชา')).toBeInTheDocument()
    expect(screen.queryByText(MOCK_USERS.student.name)).not.toBeInTheDocument()
    expect(within(nav).getByRole('link', { name: 'ค้นหาวิชา' })).toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'รายการที่สนใจ' })).not.toBeInTheDocument()
    expect(within(nav).queryByRole('link', { name: 'ตารางเรียน' })).not.toBeInTheDocument()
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
})
