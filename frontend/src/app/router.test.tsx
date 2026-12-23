import { RouterProvider, createMemoryHistory } from '@tanstack/react-router'
import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { createAppRouter } from './router.tsx'

async function renderAt(path: string) {
  const history = createMemoryHistory({ initialEntries: [path] })
  const router = createAppRouter(history)
  await router.load()
  render(<RouterProvider router={router} />)
  return router
}

describe('app router', () => {
  it('redirects / to /search', async () => {
    const router = await renderAt('/')
    expect(router.state.location.pathname).toBe('/search')
    expect(screen.getByText('ค้นหาวิชา')).toBeInTheDocument()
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
    expect(screen.getByText(expectedText)).toBeInTheDocument()
  })
})

