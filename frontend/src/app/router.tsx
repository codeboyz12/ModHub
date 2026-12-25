import {
  createRootRoute,
  createRoute,
  createRouter,
  redirect,
  type RouterHistory,
} from '@tanstack/react-router'
import { CourseDetailPage } from '../features/course_detail/index.ts'
import { SearchPage, parseSearchParams } from '../features/search/index.ts'
import { AppShell } from './AppShell.tsx'

function ComingSoon({ title }: { title: string }) {
  return (
    <main>
      <h1>{title}</h1>
      <p>ยังไม่เปิดให้ใช้</p>
    </main>
  )
}

const rootRoute = createRootRoute({
  component: AppShell,
})

const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/',
  beforeLoad: () => {
    throw redirect({ to: '/search' })
  },
})

const searchRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/search',
  validateSearch: parseSearchParams,
  component: function SearchRoute() {
    const navigate = searchRoute.useNavigate()
    return (
      <SearchPage
        params={searchRoute.useSearch()}
        onChange={(search) => void navigate({ search })}
      />
    )
  },
})

const courseDetailRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/courses/$courseId',
  component: function CourseDetailRoute() {
    const { courseId } = courseDetailRoute.useParams()
    return <CourseDetailPage key={courseId} courseId={courseId} />
  },
})

const wishlistRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/wishlist',
  component: () => <ComingSoon title="Wishlist" />,
})

const timetableRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/timetable',
  component: () => <ComingSoon title="ตาราง" />,
})

const reviewsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/reviews',
  component: () => <ComingSoon title="รีวิว" />,
})

const instructorCoursesRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/instructor/courses',
  component: () => <ComingSoon title="หน้าหลักอาจารย์" />,
})

const instructorStatsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/instructor/stats',
  component: () => <ComingSoon title="สถิติ" />,
})

const instructorNewCourseRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/instructor/courses/new',
  component: () => <ComingSoon title="เพิ่มรายวิชา" />,
})

const instructorFeedbackRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/instructor/feedback',
  component: () => <ComingSoon title="การตอบกลับ" />,
})

const routeTree = rootRoute.addChildren([
  indexRoute,
  searchRoute,
  courseDetailRoute,
  wishlistRoute,
  timetableRoute,
  reviewsRoute,
  instructorCoursesRoute,
  instructorStatsRoute,
  instructorNewCourseRoute,
  instructorFeedbackRoute,
])

export function createAppRouter(history?: RouterHistory) {
  return createRouter({ routeTree, history })
}

export const router = createAppRouter()

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}

