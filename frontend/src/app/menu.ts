import navCalendarUrl from '../assets/nav-calendar.svg'
import navFeedbackUrl from '../assets/nav-feedback.svg'
import navHeartUrl from '../assets/nav-heart.svg'
import navHomeUrl from '../assets/nav-home.svg'
import navStatsUrl from '../assets/nav-stats.svg'
import type { Role } from '../features/auth/index.ts'

export type MenuAudience = 'public' | 'student' | 'instructor'

export type MenuPath =
  | '/search'
  | '/wishlist'
  | '/timetable'
  | '/instructor/courses'
  | '/instructor/feedback'

export interface MenuItem {
  to: MenuPath
  label: string
  audience: MenuAudience
  iconUrl: string
}

export const MENU_ITEMS: readonly MenuItem[] = [
  { to: '/search', label: 'ค้นหาวิชา', audience: 'public', iconUrl: navHomeUrl },
  { to: '/wishlist', label: 'รายการที่สนใจ', audience: 'student', iconUrl: navHeartUrl },
  { to: '/timetable', label: 'ตารางเรียน', audience: 'student', iconUrl: navCalendarUrl },
  {
    to: '/instructor/courses',
    label: 'วิชาที่สอน',
    audience: 'instructor',
    iconUrl: navStatsUrl,
  },
  {
    to: '/instructor/feedback',
    label: 'ผลตอบรับ',
    audience: 'instructor',
    iconUrl: navFeedbackUrl,
  },
]

export function getMenuItems(role: Role | null | undefined): MenuItem[] {
  return MENU_ITEMS.filter((item) => {
    if (item.audience === 'public') {
      return true
    }
    return item.audience === role
  })
}
