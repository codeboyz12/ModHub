import {
  Link,
  Outlet,
  createRootRoute,
  createRoute,
  createRouter,
  redirect,
  useRouter,
  type RouterHistory,
} from '@tanstack/react-router'
import { MockLoginPage } from '../features/auth/index.ts'
import { CourseDetailPage } from '../features/course_detail/index.ts'
import { SearchPage, parseOffset, parseSearchParams } from '../features/search/index.ts'
import { AppShell } from './AppShell.tsx'

function ComingSoon({ title }: { title: string }) {
  return (
    <main>
      <h1>{title}</h1>
      <p>ยังไม่เปิดให้ใช้</p>
    </main>
  )
}

function NotFoundPage() {
  return (
    <AppShell>
      <main>
        <h1>ไม่พบหน้าที่ต้องการ</h1>
        <Link to="/search">กลับไปหน้าค้นหาวิชา</Link>
      </main>
    </AppShell>
  )
}

const rootRoute = createRootRoute({
  component: Outlet,
  notFoundComponent: NotFoundPage,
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
  validateSearch: (
    raw: Record<string, unknown>,
  ): ReturnType<typeof parseSearchParams> & { offset?: number } => ({
    ...parseSearchParams(raw),
    offset: parseOffset(raw.offset),
  }),
  component: function SearchRoute() {
    const navigate = searchRoute.useNavigate()
    const { history } = useRouter()
    const { filters, offset, ...params } = searchRoute.useSearch()
    return (
      <SearchPage
        params={params}
        offset={offset ?? 0}
        onChange={(search) => void navigate({ search })}
        onPageChange={(nextOffset) =>
          void navigate({ search: { ...params, offset: nextOffset > 0 ? nextOffset : undefined } })
        }
        filtersOpen={filters === 1}
        onOpenFilters={() => void navigate({ search: { ...params, offset, filters: 1 } })}
        onCloseFilters={() => {
          // A link straight to the filter screen has no earlier page to go back to.
          if (history.canGoBack()) {
            history.back()
          } else {
            void navigate({ search: { ...params, offset }, replace: true })
          }
        }}
        onSaveFilters={(search) => void navigate({ search, replace: true })}
      />
    )
  },
})

const courseDetailRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/courses/$courseId',
  component: function CourseDetailRoute() {
    const { courseId } = courseDetailRoute.useParams()
    return <CourseDetailPage key={courseId} courseId={courseId} />
  },
})

const wishlistRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/wishlist',
  component: () => <ComingSoon title="Wishlist" />,
})

const timetableRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/timetable',
  component: () => <ComingSoon title="ตาราง" />,
})

const reviewsRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/reviews',
  component: () => <ComingSoon title="รีวิว" />,
})

const instructorCoursesRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/instructor/courses',
  component: () => <ComingSoon title="หน้าหลักอาจารย์" />,
})

const instructorStatsRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/instructor/stats',
  component: () => <ComingSoon title="สถิติ" />,
})

const instructorNewCourseRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/instructor/courses/new',
  component: () => <ComingSoon title="เพิ่มรายวิชา" />,
})

const instructorFeedbackRoute = createRoute({
  getParentRoute: () => appShellRoute,
  path: '/instructor/feedback',
  component: () => <ComingSoon title="การตอบกลับ" />,
})

const routeTree = rootRoute.addChildren([
  mockLoginRoute,
  appShellRoute.addChildren([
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
