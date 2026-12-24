import {
  Outlet,
  createRootRoute,
  createRoute,
  createRouter,
  redirect,
  type RouterHistory,
} from '@tanstack/react-router'
import { MockLoginPage } from '../features/auth/index.ts'
import { SearchPage, parseSearchParams } from '../features/search/index.ts'
import { AppShell } from './AppShell.tsx'

const rootRoute = createRootRoute({
  component: Outlet,
})

const mockLoginRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/login/mock',
  validateSearch: (search: Record<string, unknown>) => ({
    redirect_to:
      typeof search.redirect_to === 'string' ? search.redirect_to : undefined,
  }),
  component: function MockLoginRoute() {
    const { redirect_to } = mockLoginRoute.useSearch()
    return <MockLoginPage redirectTo={redirect_to} />
  },
})

const appShellRoute = createRoute({
  getParentRoute: () => rootRoute,
  id: 'app-shell',
  component: AppShell,
})

const indexRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/',
  beforeLoad: () => {
    throw redirect({ to: '/search' })
  },
})

const searchRoute = createRoute({
  getParentRoute: () => appShellRoute,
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
  getParentRoute: () => appShellRoute,
  path: '/courses/$courseId',
  component: function CourseDetailPlaceholder() {
    const { courseId } = courseDetailRoute.useParams()
    return <main>รายละเอียดวิชา {courseId}</main>
  },
})

const wishlistRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/wishlist',
  component: () => <main>รายการที่สนใจ</main>,
})

const timetableRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/timetable',
  component: () => <main>ตารางเรียน</main>,
})

const instructorCoursesRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/instructor/courses',
  component: () => <main>วิชาที่สอน</main>,
})

const instructorFeedbackRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/instructor/feedback',
  component: () => <main>ผลตอบรับ</main>,
})

const routeTree = rootRoute.addChildren([
  mockLoginRoute,
  appShellRoute.addChildren([
    indexRoute,
    searchRoute,
    courseDetailRoute,
    wishlistRoute,
    timetableRoute,
    instructorCoursesRoute,
    instructorFeedbackRoute,
  ]),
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
