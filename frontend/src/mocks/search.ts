import { HttpResponse, http } from 'msw'
import type { components } from '../shared/api/index.ts'
import { mockCourses } from './courses.ts'

type CourseCard = components['schemas']['CourseCard']
type DepartmentList = components['schemas']['DepartmentList']
type Section = components['schemas']['Section']
type SearchResponse = components['schemas']['SearchResponse']

// In order of code, like the backend (specs/S1/SCRUM-21/design.md).
const courses: CourseCard[] = mockCourses
  .map(({ detail, ...card }) => {
    void detail
    return card
  })
  .sort((a, b) => a.code.localeCompare(b.code))

function parseLimit(raw: string | null) {
  const parsed = Number(raw)
  if (!raw || !Number.isInteger(parsed)) {
    return 20
  }
  return Math.min(50, Math.max(1, parsed))
}

function parseOffsetParam(raw: string | null) {
  const parsed = Number(raw)
  if (!raw || !Number.isInteger(parsed) || parsed < 0) {
    return 0
  }
  return parsed
}

function matches(course: CourseCard, q: string) {
  const text = [
    course.code,
    course.name_th,
    course.name_en,
    ...course.sections.map((section) => section.instructor_name),
  ]
    .join('\n')
    .toLowerCase()
  return q
    .toLowerCase()
    .split(/\s+/)
    .every((word) => text.includes(word))
}

// Day and time must hold for the same section: one of the days, and inside one of the time ranges.
function sectionMatches(section: Section, days: string[], times: string[]) {
  const inside = (range: string) => {
    const [from, to] = range.split('-')
    return section.start_time >= from && section.end_time <= to
  }
  return (
    (days.length === 0 || days.includes(String(section.day_of_week))) &&
    (times.length === 0 || times.some(inside))
  )
}

export const searchHandlers = [
  http.get('*/api/courses/departments', () =>
    HttpResponse.json<DepartmentList>({
      items: [...new Set(courses.map((course) => course.department))].sort(),
    }),
  ),
  http.get('*/api/courses/search', ({ request }) => {
    const query = new URL(request.url).searchParams
    const limit = parseLimit(query.get('limit'))
    const offset = parseOffsetParam(query.get('offset'))
    const depts = query.getAll('dept')
    const found = courses
      .filter((course) => matches(course, query.get('q') ?? ''))
      .filter((course) => depts.length === 0 || depts.includes(course.department))
      .map((course) => ({
        ...course,
        sections: course.sections.filter((section) =>
          sectionMatches(section, query.getAll('day'), query.getAll('time')),
        ),
      }))
      .filter((course) => course.sections.length > 0)
    return HttpResponse.json<SearchResponse>({
      items: found.slice(offset, offset + limit),
      total: found.length,
      limit,
      offset,
    })
  }),
]
