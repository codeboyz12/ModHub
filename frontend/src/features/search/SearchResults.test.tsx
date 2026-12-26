import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createMemoryHistory } from '@tanstack/react-router'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { createAppRouter } from '../../app/router.tsx'
import { mockCourses } from '../../mocks/courses.ts'
import { server } from '../../mocks/server.ts'
import { renderApp } from '../../test/renderApp.tsx'

async function renderAppWithClient(path: string) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const router = createAppRouter(createMemoryHistory({ initialEntries: [path] }))
  await router.load()
  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )
  return { router, queryClient }
}

function refuseSearch() {
  server.use(
    http.get('*/api/courses/search', () =>
      HttpResponse.json(
        {
          type: 'about:blank',
          title: 'Bad Request',
          status: 400,
          detail: 'One or more parameters are invalid.',
          code: 'validation_error',
          invalid_params: [{ name: 'q', in: 'query', reason: 'invalid' }],
        },
        {
          status: 400,
          headers: { 'Content-Type': 'application/problem+json' },
        },
      ),
    ),
  )
}

describe('SearchResults', () => {
  it('renders one CourseCard per course and navigates to course detail (R5, SCRUM-19 R9)', async () => {
    const router = await renderApp('/search?q=MTH335')

    const list = await screen.findByRole('list', { name: 'ผลการค้นหารายวิชา' })
    expect(within(list).getAllByRole('listitem')).toHaveLength(1)
    expect(screen.getByText('พบ 1 วิชา')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
    expect(screen.getByText('Applied Statistics')).toBeInTheDocument()
    expect(screen.getByText('4.5 (12 รีวิว)')).toBeInTheDocument()
    expect(screen.getByTestId('favorite-slot')).toBeEmptyDOMElement()
    expect(
      screen.queryByRole('navigation', { name: 'เปลี่ยนหน้าผลการค้นหา' }),
    ).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('link', { name: /MTH335/ }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/courses/101'))
    expect(await screen.findByText('Applied Statistics (3 หน่วยกิต)')).toBeInTheDocument()
  })

  it('shows a loading state while the search request is in flight (R7, SCRUM-19 R12)', async () => {
    let resolveRequest!: () => void
    const pending = new Promise<void>((resolve) => {
      resolveRequest = resolve
    })

    server.use(
      http.get('*/api/courses/search', async () => {
        await pending
        return HttpResponse.json({
          items: [mockCourses[0]],
          total: 1,
          limit: 20,
          offset: 0,
        })
      }),
    )

    await renderApp('/search')

    const status = screen.getByRole('status')
    expect(status).toHaveAttribute('aria-busy', 'true')
    expect(status).toHaveTextContent('กำลังค้นหารายวิชา...')

    resolveRequest()
    expect(await screen.findByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
  })

  it('shows an empty state when no courses match (R6)', async () => {
    await renderApp('/search?q=no-such-course-xyz')

    expect(await screen.findByText('พบ 0 วิชา')).toBeInTheDocument()
    expect(screen.getByText('ไม่พบรายวิชาที่ตรงกับเงื่อนไข')).toBeInTheDocument()
    expect(
      screen.queryByRole('navigation', { name: 'เปลี่ยนหน้าผลการค้นหา' }),
    ).not.toBeInTheDocument()
  })

  it('shows an error state on 500, enters loading on retry, and recovers', async () => {
    let attempts = 0
    let resolveRetry!: () => void
    const pendingRetry = new Promise<void>((resolve) => {
      resolveRetry = resolve
    })

    server.use(
      http.get('*/api/courses/search', async () => {
        attempts += 1
        if (attempts === 1) {
          return HttpResponse.json(
            {
              type: 'about:blank',
              title: 'Internal Server Error',
              status: 500,
              detail: 'Unexpected error',
              code: 'internal_error',
            },
            {
              status: 500,
              headers: { 'Content-Type': 'application/problem+json' },
            },
          )
        }
        await pendingRetry
        return HttpResponse.json({
          items: [mockCourses[0]],
          total: 1,
          limit: 20,
          offset: 0,
        })
      }),
    )

    await renderApp('/search')

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('ไม่สามารถโหลดรายวิชาได้')

    fireEvent.click(within(alert).getByRole('button', { name: 'ลองใหม่อีกครั้ง' }))

    const status = await screen.findByRole('status')
    expect(status).toHaveAttribute('aria-busy', 'true')

    resolveRetry()
    expect(await screen.findByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
  })

  it('shows a safe validation error message on 400 without echoing user input', async () => {
    refuseSearch()

    await renderApp('/search?q=bad-input-token')

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('เงื่อนไขการค้นหาไม่ถูกต้อง')
    expect(alert).not.toHaveTextContent('bad-input-token')
    expect(within(alert).queryByRole('button')).not.toBeInTheDocument()
  })

  it.each(['/search', '/search?offset=20'])(
    'does not blame the search on 400 when the user did not search or filter (%s)',
    async (path) => {
      refuseSearch()

      await renderApp(path)

      const alert = await screen.findByRole('alert')
      expect(alert).toHaveTextContent('ไม่สามารถโหลดรายวิชาได้')
      expect(alert).not.toHaveTextContent('เงื่อนไขการค้นหาไม่ถูกต้อง')
      expect(within(alert).getByRole('button', { name: 'ลองใหม่อีกครั้ง' })).toBeInTheDocument()
    },
  )

  it('blames the filters on 400 when only a filter is set', async () => {
    refuseSearch()

    await renderApp('/search?day=1')

    expect(await screen.findByRole('alert')).toHaveTextContent('เงื่อนไขการค้นหาไม่ถูกต้อง')
  })

  it('lists courses by code before any search', async () => {
    await renderApp('/search')

    const list = await screen.findByRole('list', { name: 'ผลการค้นหารายวิชา' })
    const codes = within(list)
      .getAllByRole('heading')
      .map((heading) => heading.textContent)
    expect(codes).toHaveLength(20)
    expect(codes.slice(0, 3)).toEqual(['MTH211', 'MTH224', 'MTH232'])
    expect(codes).toEqual([...codes].sort())
  })

  it('keeps showing loaded cards when a background refetch fails', async () => {
    const { queryClient } = await renderAppWithClient('/search?q=MTH335')

    expect(await screen.findByRole('heading', { name: 'MTH335' })).toBeInTheDocument()

    server.use(
      http.get('*/api/courses/search', () =>
        HttpResponse.json(
          {
            type: 'about:blank',
            title: 'Internal Server Error',
            status: 500,
            detail: 'Unexpected error',
            code: 'internal_error',
          },
          {
            status: 500,
            headers: { 'Content-Type': 'application/problem+json' },
          },
        ),
      ),
    )

    await queryClient.refetchQueries()
    await waitFor(() =>
      expect(queryClient.getQueryState(['courses', 'search', { q: 'MTH335' }])?.status).toBe(
        'error',
      ),
    )

    expect(screen.getByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('pages forward and backward through results and syncs offset in the URL', async () => {
    const router = await renderApp('/search')

    const list = await screen.findByRole('list', { name: 'ผลการค้นหารายวิชา' })
    expect(within(list).getAllByRole('listitem')).toHaveLength(20)
    expect(screen.getByText('พบ 25 วิชา')).toBeInTheDocument()
    expect(screen.getByText('แสดง 1–20 จาก 25')).toBeInTheDocument()

    const prevButton = screen.getByRole('button', { name: 'ก่อนหน้า' })
    const nextButton = screen.getByRole('button', { name: 'ถัดไป' })
    expect(prevButton).toBeDisabled()
    expect(nextButton).toBeEnabled()

    fireEvent.click(nextButton)

    await waitFor(() => expect(router.state.location.search).toEqual({ offset: 20 }))
    expect(await screen.findByText('แสดง 21–25 จาก 25')).toBeInTheDocument()
    expect(
      within(screen.getByRole('list', { name: 'ผลการค้นหารายวิชา' })).getAllByRole('listitem'),
    ).toHaveLength(5)
    expect(screen.getByRole('button', { name: 'ก่อนหน้า' })).toBeEnabled()
    expect(screen.getByRole('button', { name: 'ถัดไป' })).toBeDisabled()

    fireEvent.click(screen.getByRole('button', { name: 'ก่อนหน้า' }))

    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(await screen.findByText('แสดง 1–20 จาก 25')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
  })

  it('lets a non-aligned offset like ?offset=5 go back to offset 0 to see the first courses', async () => {
    const router = await renderApp('/search?offset=5')

    expect(await screen.findByText('แสดง 6–25 จาก 25')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'MTH211' })).not.toBeInTheDocument()

    const prevButton = screen.getByRole('button', { name: 'ก่อนหน้า' })
    const nextButton = screen.getByRole('button', { name: 'ถัดไป' })
    expect(prevButton).toBeEnabled()
    expect(nextButton).toBeDisabled()

    fireEvent.click(prevButton)

    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(await screen.findByRole('heading', { name: 'MTH211' })).toBeInTheDocument()
    expect(screen.getByText('แสดง 1–20 จาก 25')).toBeInTheDocument()
  })

  it('preserves offset when closing a filter screen opened from a direct link', async () => {
    const router = await renderApp('/search?offset=5&filters=1')

    fireEvent.click(await screen.findByRole('button', { name: 'กลับ' }))

    await waitFor(() => expect(router.state.location.search).toEqual({ offset: 5 }))
    expect(await screen.findByText('แสดง 6–25 จาก 25')).toBeInTheDocument()
  })

  it('ignores invalid offset values and resets to page 1 on a new search', async () => {
    const router = await renderApp('/search?offset=-5')
    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(await screen.findByText('แสดง 1–20 จาก 25')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'ถัดไป' }))
    await waitFor(() => expect(router.state.location.search).toEqual({ offset: 20 }))

    fireEvent.change(screen.getByRole('textbox', { name: 'คำค้นหา' }), {
      target: { value: 'MTH335' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'ค้นหา' }))

    await waitFor(() => expect(router.state.location.search).toEqual({ q: 'MTH335' }))
    expect(await screen.findByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
  })

  it('shows an out-of-range page state and returns to page 1 when offset exceeds total', async () => {
    const router = await renderApp('/search?offset=100')

    expect(await screen.findByText('ไม่มีรายวิชาในหน้านี้')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'กลับไปหน้าแรก' }))

    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(await screen.findByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
  })
})
