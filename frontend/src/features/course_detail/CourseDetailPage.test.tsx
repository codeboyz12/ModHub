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
import { describe, expect, it } from 'vitest'
import { mockCourses } from '../../mocks/courses.ts'
import { server } from '../../mocks/server.ts'
import { CourseCard } from './CourseCard.tsx'
import { CourseDetailPage as BarrelCourseDetailPage } from './index.ts'
import { CourseDetailPage } from './CourseDetailPage.tsx'

async function renderDetailPage(courseId: string) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  })
  const rootRoute = createRootRoute()
  const searchRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: '/search',
    component: () => <main>ค้นหาวิชา</main>,
  })
  const courseDetailRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: '/courses/$courseId',
    component: function DetailRoute() {
      const params = courseDetailRoute.useParams()
      return <CourseDetailPage courseId={params.courseId} />
    },
  })
  const router = createRouter({
    routeTree: rootRoute.addChildren([searchRoute, courseDetailRoute]),
    history: createMemoryHistory({ initialEntries: [`/courses/${courseId}`] }),
  })
  await router.load()
  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )
  return { router, queryClient }
}

describe('CourseDetailPage', () => {
  it('renders a loading state while the course request is in flight (R12)', async () => {
    let resolveRequest!: () => void
    const pending = new Promise<void>((resolve) => {
      resolveRequest = resolve
    })

    server.use(
      http.get('*/api/courses/:courseId', async () => {
        await pending
        return HttpResponse.json(mockCourses[0])
      }),
    )

    await renderDetailPage('101')

    const status = screen.getByRole('status')
    expect(status).toHaveAttribute('aria-busy', 'true')
    expect(status).toHaveTextContent('กำลังโหลดรายละเอียดวิชา...')

    resolveRequest()
    expect(
      await screen.findByRole('heading', { name: 'MTH335' }),
    ).toBeInTheDocument()
  })

  it('renders course info, multi-line detail, all sections, reviews empty state, and promo posts tab (R11, Q6, Q7)', async () => {
    await renderDetailPage('101')

    expect(
      await screen.findByRole('heading', { name: 'MTH335' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Applied Statistics (3 หน่วยกิต)')).toBeInTheDocument()
    expect(screen.getByText('(สถิติประยุกต์)')).toBeInTheDocument()
    expect(screen.getByText('4.5 (12 รีวิว)')).toBeInTheDocument()
    expect(screen.getByText('MTH')).toBeInTheDocument()

    // Hero instructor summary indicates additional instructors across sections
    expect(screen.getByText('สมชาย ตัวอย่าง (+อีก 1 ท่าน)')).toBeInTheDocument()

    // Multi-paragraph detail preserves newline breaks (SCRUM-57)
    const description = screen.getByText(/การวิเคราะห์ข้อมูลเชิงสถิติ/)
    expect(description.textContent).toContain('\n\n')
    expect(description.textContent).toContain('เหมาะสำหรับนักศึกษาที่ต้องการนำสถิติ')

    // All sections listed
    expect(screen.getByText('Sec 1')).toBeInTheDocument()
    expect(screen.getByText('จันทร์ 09:00–12:00')).toBeInTheDocument()
    expect(screen.getByText('Sec 2')).toBeInTheDocument()
    expect(screen.getByText('สมหญิง สมมติ')).toBeInTheDocument()
    expect(screen.getByText('พุธ 13:00–16:00')).toBeInTheDocument()

    // Empty favorite slot (Sprint 1)
    expect(screen.getByTestId('favorite-slot')).toBeEmptyDOMElement()

    // Reviews placeholder on default details tab
    expect(screen.getByText('ยังไม่มีรีวิวสำหรับวิชานี้')).toBeInTheDocument()

    // Switch to posts tab for promo posts placeholder
    const postsTab = screen.getByRole('tab', { name: 'โพสต์' })
    fireEvent.click(postsTab)
    expect(postsTab).toHaveAttribute('aria-selected', 'true')
    expect(
      screen.getByText('ยังไม่มีโพสต์ประชาสัมพันธ์จากผู้สอน'),
    ).toBeInTheDocument()
  })

  it('handles null name_en, detail, instructor_name, and average_rating fallbacks (R11, Q6)', async () => {
    await renderDetailPage('103')

    expect(
      await screen.findByRole('heading', { name: 'MTH451' }),
    ).toBeInTheDocument()
    expect(screen.getByText('คณิตศาสตร์การเงิน (3 หน่วยกิต)')).toBeInTheDocument()
    expect(screen.getByText('ยังไม่มีรีวิว')).toBeInTheDocument()
    expect(screen.queryByText(/0 รีวิว/)).not.toBeInTheDocument()
    expect(screen.getByText('ยังไม่มีคำอธิบายรายวิชา')).toBeInTheDocument()
    expect(screen.getAllByText('ยังไม่ระบุผู้สอน').length).toBeGreaterThan(0)
  })

  it('renders a not-found state when the course does not exist (404)', async () => {
    await renderDetailPage('999')

    expect(
      await screen.findByRole('heading', { name: 'ไม่พบรายวิชานี้' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: 'กลับไปหน้าค้นหาวิชา' }),
    ).toHaveAttribute('href', '/search')
  })

  it('renders a not-found state for an invalid course id without crashing', async () => {
    await renderDetailPage('abc')

    expect(
      await screen.findByRole('heading', { name: 'ไม่พบรายวิชานี้' }),
    ).toBeInTheDocument()
  })

  it('renders an error state on 500, shows loading state while retrying, and recovers (R12)', async () => {
    let attempts = 0
    let resolveRetry!: () => void
    const pendingRetry = new Promise<void>((resolve) => {
      resolveRetry = resolve
    })

    server.use(
      http.get('*/api/courses/:courseId', async () => {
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
        return HttpResponse.json(mockCourses[0])
      }),
    )

    await renderDetailPage('101')

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'ไม่สามารถโหลดข้อมูลรายวิชาได้',
    )

    fireEvent.click(screen.getByRole('button', { name: 'ลองใหม่อีกครั้ง' }))

    const status = await screen.findByRole('status')
    expect(status).toHaveAttribute('aria-busy', 'true')
    expect(status).toHaveTextContent('กำลังโหลดรายละเอียดวิชา...')

    resolveRetry()
    expect(
      await screen.findByRole('heading', { name: 'MTH335' }),
    ).toBeInTheDocument()
  })

  it('keeps showing the loaded course when a background refetch fails with 500', async () => {
    const { queryClient } = await renderDetailPage('101')

    expect(
      await screen.findByRole('heading', { name: 'MTH335' }),
    ).toBeInTheDocument()

    server.use(
      http.get('*/api/courses/:courseId', () =>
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
      expect(queryClient.getQueryState(['courses', 'detail', 101])?.status).toBe(
        'error',
      ),
    )

    expect(screen.getByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('navigates from CourseCard to CourseDetailPage (R10)', async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })
    const rootRoute = createRootRoute()
    const indexRoute = createRoute({
      getParentRoute: () => rootRoute,
      path: '/',
      component: () => <CourseCard course={mockCourses[0]} />,
    })
    const searchRoute = createRoute({
      getParentRoute: () => rootRoute,
      path: '/search',
      component: () => <main>ค้นหาวิชา</main>,
    })
    const courseDetailRoute = createRoute({
      getParentRoute: () => rootRoute,
      path: '/courses/$courseId',
      component: function DetailRoute() {
        const { courseId } = courseDetailRoute.useParams()
        return <CourseDetailPage courseId={courseId} />
      },
    })
    const router = createRouter({
      routeTree: rootRoute.addChildren([
        indexRoute,
        searchRoute,
        courseDetailRoute,
      ]),
      history: createMemoryHistory({ initialEntries: ['/'] }),
    })
    await router.load()
    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    )

    fireEvent.click(screen.getByRole('link', { name: /MTH335/ }))

    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/courses/101')
    })
    expect(
      await screen.findByText('Applied Statistics (3 หน่วยกิต)'),
    ).toBeInTheDocument()
  })

  it('exports CourseDetailPage from the feature barrel', () => {
    expect(BarrelCourseDetailPage).toBe(CourseDetailPage)
  })
})
