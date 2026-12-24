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
  component: () => <main>รายการที่สนใจ</main>,
})

const timetableRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/timetable',
  component: () => <main>ตารางเรียน</main>,
})

const instructorCoursesRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/instructor/courses',
  component: () => <main>วิชาที่สอน</main>,
})

const instructorFeedbackRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/instructor/feedback',
  component: () => <main>ผลตอบรับ</main>,
})

const routeTree = rootRoute.addChildren([
  indexRoute,
  searchRoute,
  courseDetailRoute,
  wishlistRoute,
  timetableRoute,
  instructorCoursesRoute,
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

