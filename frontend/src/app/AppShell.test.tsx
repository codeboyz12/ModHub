import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createMemoryHistory } from '@tanstack/react-router'
import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { MOCK_USERS, createCurrentUserHandler } from '../features/auth/handlers.ts'
import type { CurrentUser } from '../features/auth/index.ts'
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

const PUBLIC_LINKS = [['ค้นหาวิชา', '/search']]

describe('AppShell', () => {
  it('R8: anonymous sees the login link and public links only', async () => {
    const { nav } = await renderAppShell(null)

    const loginLink = await screen.findByRole('link', { name: 'เข้าสู่ระบบ' })
    expect(loginLink).toHaveAttribute('href', '/api/auth/login')
    expect(screen.getByRole('link', { name: 'ModHub' })).toHaveAttribute('href', '/search')

    expect(links(nav)).toEqual(PUBLIC_LINKS)
  })

  it('R6: student sees student links and no instructor link', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.student)

    expect(await screen.findByText(MOCK_USERS.student.name)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'ModHub' })).toHaveAttribute('href', '/search')
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()

    expect(links(nav)).toEqual([
      ['หน้าหลัก', '/search'],
      ['ตาราง', '/timetable'],
      ['รีวิว', '/reviews'],
      ['Wishlist', '/wishlist'],
    ])
  })

  it('R7: instructor sees instructor links, no student link and no course search', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.instructor)

    expect(await screen.findByText(MOCK_USERS.instructor.name)).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'เข้าสู่ระบบ' })).not.toBeInTheDocument()

    expect(links(nav)).toEqual([
      ['หน้าหลัก', '/instructor/courses'],
      ['สถิติ', '/instructor/stats'],
      ['เพิ่มรายวิชา', '/instructor/courses/new'],
      ['การตอบกลับ', '/instructor/feedback'],
    ])
  })

  it('R15: admin sees public links only', async () => {
    const { nav } = await renderAppShell(MOCK_USERS.admin)

    expect(await screen.findByText(MOCK_USERS.admin.name)).toBeInTheDocument()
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
})
