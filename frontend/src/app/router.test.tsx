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
    ['/courses/101', 'รายละเอียดวิชา 101'],
    ['/wishlist', 'รายการที่สนใจ'],
    ['/timetable', 'ตารางเรียน'],
    ['/instructor/courses', 'วิชาที่สอน'],
    ['/instructor/feedback', 'ผลตอบรับ'],
  ])('renders placeholder page for %s', async (path, expectedText) => {
    await renderAt(path)
    expect(screen.getByRole('main')).toHaveTextContent(expectedText)
  })

  it('renders /login/mock standalone without the app shell navigation', async () => {
    await renderAt('/login/mock')
    expect(screen.getByRole('main')).toHaveTextContent('KMUTT ELECTIVE PLANNER')
    expect(
      screen.queryByRole('navigation', { name: 'เมนูหลัก' }),
    ).not.toBeInTheDocument()
  })
})
