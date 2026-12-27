import navAddUrl from '../assets/nav-add.svg'
import navCalendarUrl from '../assets/nav-calendar.svg'
import navFeedbackUrl from '../assets/nav-feedback.svg'
import navHeartUrl from '../assets/nav-heart.svg'
import navHomeUrl from '../assets/nav-home.svg'
import navStarUrl from '../assets/nav-star.svg'
import navStatsUrl from '../assets/nav-stats.svg'
import type { Role } from '../features/auth/index.ts'

export type MenuPath =
  | '/search'
  | '/timetable'
  | '/reviews'
  | '/wishlist'
  | '/instructor/courses'
  | '/instructor/stats'
  | '/instructor/courses/new'
  | '/instructor/feedback'

export interface MenuItem {
  to: MenuPath
  label: string
  iconUrl: string
}

const PUBLIC_MENU: readonly MenuItem[] = [
  { to: '/search', label: 'ค้นหาวิชา', iconUrl: navHomeUrl },
  { to: '/timetable', label: 'ตาราง', iconUrl: navCalendarUrl },
]

const STUDENT_MENU: readonly MenuItem[] = [
  { to: '/search', label: 'หน้าหลัก', iconUrl: navHomeUrl },
  { to: '/timetable', label: 'ตาราง', iconUrl: navCalendarUrl },
  { to: '/reviews', label: 'รีวิว', iconUrl: navStarUrl },
  { to: '/wishlist', label: 'Wishlist', iconUrl: navHeartUrl },
]

const INSTRUCTOR_MENU: readonly MenuItem[] = [
  { to: '/instructor/courses', label: 'หน้าหลัก', iconUrl: navHomeUrl },
  { to: '/instructor/stats', label: 'สถิติ', iconUrl: navStatsUrl },
  { to: '/instructor/courses/new', label: 'เพิ่มรายวิชา', iconUrl: navAddUrl },
  { to: '/instructor/feedback', label: 'การตอบกลับ', iconUrl: navFeedbackUrl },
]

export function getMenuItems(role: Role | null | undefined): readonly MenuItem[] {
  if (role === 'student') {
    return STUDENT_MENU
  }
  if (role === 'instructor') {
    return INSTRUCTOR_MENU
  }
  return PUBLIC_MENU
}
