import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createMemoryHistory } from '@tanstack/react-router'
import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { createAppRouter } from './router.tsx'

async function renderAt(path: string) {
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
  return router
}

describe('app router', () => {
  it('redirects / to /search', async () => {
    const router = await renderAt('/')
    expect(router.state.location.pathname).toBe('/search')
    expect(screen.getByRole('main')).toHaveTextContent('ค้นหาวิชา')
  })

  it.each([
    ['/search', 'ค้นหาวิชา'],
    ['/wishlist', 'Wishlist'],
    ['/timetable', 'ตาราง'],
    ['/reviews', 'รีวิว'],
    ['/instructor/courses', 'หน้าหลักอาจารย์'],
    ['/instructor/stats', 'สถิติ'],
    ['/instructor/courses/new', 'เพิ่มรายวิชา'],
    ['/instructor/feedback', 'การตอบกลับ'],
  ])('renders placeholder page for %s', async (path, expectedText) => {
    await renderAt(path)
    expect(screen.getByRole('main')).toHaveTextContent(expectedText)
  })

  it('renders CourseDetailPage for /courses/101', async () => {
    await renderAt('/courses/101')
    expect(
      await screen.findByRole('heading', { name: 'MTH335' }),
    ).toBeInTheDocument()
  })

  it('renders /login/mock standalone without the app shell navigation', async () => {
    await renderAt('/login/mock')
    expect(screen.getByRole('main')).toHaveTextContent('KMUTT ELECTIVE PLANNER')
    expect(
      screen.queryByRole('navigation', { name: 'เมนูหลัก' }),
    ).not.toBeInTheDocument()
  })

  it('keeps the app shell navigation on unknown routes (404)', async () => {
    await renderAt('/no-such-page')
    expect(
      screen.getByRole('navigation', { name: 'เมนูหลัก' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('main')).toHaveTextContent('ไม่พบหน้าที่ต้องการ')
    expect(
      screen.getByRole('link', { name: 'กลับไปหน้าค้นหาวิชา' }),
    ).toHaveAttribute('href', '/search')
  })
})
