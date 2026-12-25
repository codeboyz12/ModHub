import type { components } from '../../shared/api/index.ts'

type Section = components['schemas']['Section']

const THAI_DAY_NAMES: Record<number, string> = {
  1: 'จันทร์',
  2: 'อังคาร',
  3: 'พุธ',
  4: 'พฤหัสบดี',
  5: 'ศุกร์',
  6: 'เสาร์',
  7: 'อาทิตย์',
}

export function formatDayName(dayOfWeek: number): string {
  return THAI_DAY_NAMES[dayOfWeek] ?? ''
}

export function formatTimeRange(startTime: string, endTime: string): string {
  return `${startTime}–${endTime}`
}

export function formatSectionSummary(sections: Section[]): string {
  const first = sections[0]
  if (!first) {
    return 'ยังไม่ระบุเวลาเรียน'
  }
  const day = formatDayName(first.day_of_week)
  const time = formatTimeRange(first.start_time, first.end_time)
  const summary = `${day} ${time} · Sec ${first.section_no}`
  if (sections.length > 1) {
    return `${summary} (+อีก ${sections.length - 1} กลุ่ม)`
  }
  return summary
}
