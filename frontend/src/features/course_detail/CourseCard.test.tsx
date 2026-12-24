import {
  RouterProvider,
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
} from '@tanstack/react-router'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'
import type { components } from '../../shared/api/index.ts'
import { CourseCard as BarrelCourseCard } from './index.ts'
import { CourseCard } from './CourseCard.tsx'

type CourseCardData = components['schemas']['CourseCard']

const baseCourse: CourseCardData = {
  course_id: 101,
  code: 'MTH335',
  name_th: 'สถิติประยุกต์',
  name_en: 'Applied Statistics',
  department: 'MTH',
  credits: 3,
  average_rating: 4.5,
  review_count: 12,
  sections: [
    {
      section_id: 1001,
      section_no: '1',
      instructor_name: 'สมชาย ตัวอย่าง',
      day_of_week: 1,
      start_time: '09:00',
      end_time: '12:00',
    },
  ],
}

async function renderCard(course: CourseCardData, favoriteSlot?: ReactNode) {
  const rootRoute = createRootRoute()
  const indexRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: '/',
    component: () => <CourseCard course={course} favoriteSlot={favoriteSlot} />,
  })
  const courseDetailRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: '/courses/$courseId',
    component: function DetailStub() {
      const { courseId } = courseDetailRoute.useParams()
      return <main>Course detail {courseId}</main>
    },
  })
  const router = createRouter({
    routeTree: rootRoute.addChildren([indexRoute, courseDetailRoute]),
    history: createMemoryHistory({ initialEntries: ['/'] }),
  })
  await router.load()
  render(<RouterProvider router={router} />)
  return router
}

describe('CourseCard', () => {
  it('renders code, English name, instructor, credits, schedule, and rating (R9)', async () => {
    await renderCard(baseCourse)

    expect(screen.getByRole('heading', { name: 'MTH335' })).toBeInTheDocument()
    expect(screen.getByText('Applied Statistics')).toBeInTheDocument()
    expect(screen.queryByText('สถิติประยุกต์')).not.toBeInTheDocument()
    expect(
      screen.getByText(
        (_, el) =>
          el?.tagName === 'P' &&
          el.textContent === 'สอนโดย สมชาย ตัวอย่าง · 3 หน่วยกิต',
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('จันทร์ 09:00–12:00 · Sec 1')).toBeInTheDocument()
    expect(screen.getByText('4.5 (12 รีวิว)')).toBeInTheDocument()
  })

  it('shows ยังไม่มีรีวิว and never 0 when average_rating is null (R9, Q6)', async () => {
    await renderCard({
      ...baseCourse,
      average_rating: null,
      review_count: 0,
    })

    expect(screen.getByText('ยังไม่มีรีวิว')).toBeInTheDocument()
    expect(screen.queryByText(/^0(\.0)?\b/)).not.toBeInTheDocument()
    expect(screen.queryByText(/0 รีวิว/)).not.toBeInTheDocument()
  })

  it('falls back to Thai name, missing instructor, and empty sections (R9)', async () => {
    await renderCard({
      ...baseCourse,
      name_en: null,
      sections: [],
    })

    expect(screen.getByText('สถิติประยุกต์')).toBeInTheDocument()
    expect(
      screen.getByText(
        (_, el) =>
          el?.tagName === 'P' &&
          el.textContent === 'ยังไม่ระบุผู้สอน · 3 หน่วยกิต',
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('ยังไม่ระบุเวลาเรียน')).toBeInTheDocument()
  })

  it('shows ยังไม่ระบุผู้สอน when the first section has no instructor (R9)', async () => {
    await renderCard({
      ...baseCourse,
      sections: [
        {
          ...baseCourse.sections[0],
          instructor_name: null,
        },
      ],
    })

    expect(
      screen.getByText(
        (_, el) =>
          el?.tagName === 'P' &&
          el.textContent === 'ยังไม่ระบุผู้สอน · 3 หน่วยกิต',
      ),
    ).toBeInTheDocument()
  })

  it('shows the first section and remaining count when there are multiple sections (R9)', async () => {
    await renderCard({
      ...baseCourse,
      sections: [
        baseCourse.sections[0],
        {
          section_id: 1002,
          section_no: '2',
          instructor_name: 'สมหญิง สมมติ',
          day_of_week: 3,
          start_time: '13:00',
          end_time: '16:00',
        },
        {
          section_id: 1003,
          section_no: '3',
          instructor_name: 'สมหมาย ทดสอบ',
          day_of_week: 5,
          start_time: '09:00',
          end_time: '12:00',
        },
      ],
    })

    expect(
      screen.getByText(
        (_, el) =>
          el?.tagName === 'SPAN' &&
          el.textContent === 'จันทร์ 09:00–12:00 · Sec 1 (+อีก 2 กลุ่ม)',
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('(+อีก 2 กลุ่ม)')).toBeInTheDocument()
  })

  it('renders an empty favorite slot by default and keeps custom slot content outside the link (R9)', async () => {
    await renderCard(baseCourse)
    const emptySlot = screen.getByTestId('favorite-slot')
    expect(emptySlot).toBeEmptyDOMElement()
    const link = screen.getByRole('link', { name: /MTH335/ })
    expect(link).not.toContainElement(emptySlot)
  })

  it('renders passed favoriteSlot outside the card link (R9)', async () => {
    await renderCard(baseCourse, <button type="button">บันทึกวิชา</button>)

    const button = screen.getByRole('button', { name: 'บันทึกวิชา' })
    const slot = screen.getByTestId('favorite-slot')
    const link = screen.getByRole('link', { name: /MTH335/ })

    expect(slot).toContainElement(button)
    expect(link).not.toContainElement(button)
  })

  it('navigates to /courses/$courseId when clicked (R10)', async () => {
    const router = await renderCard(baseCourse)
    const link = screen.getByRole('link', { name: /MTH335/ })

    expect(link).toHaveAttribute('href', '/courses/101')
    fireEvent.click(link)

    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/courses/101')
    })
    expect(await screen.findByText('Course detail 101')).toBeInTheDocument()
  })

  it('exports CourseCard from the feature barrel', () => {
    expect(BarrelCourseCard).toBe(CourseCard)
  })
})
