import { HttpResponse, http } from 'msw'
import type { components } from '../shared/api/index.ts'

type CourseCard = components['schemas']['CourseCard']
type DepartmentList = components['schemas']['DepartmentList']
type Section = components['schemas']['Section']
type SearchResponse = components['schemas']['SearchResponse']

// Invented courses and instructors.
const courses: CourseCard[] = [
  {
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
      {
        section_id: 1002,
        section_no: '2',
        instructor_name: 'สมหญิง สมมติ',
        day_of_week: 3,
        start_time: '13:00',
        end_time: '16:00',
      },
    ],
  },
  {
    course_id: 102,
    code: 'MTH342',
    name_th: 'ทฤษฎีกราฟ',
    name_en: 'Graph Theory',
    department: 'MTH',
    credits: 3,
    average_rating: null,
    review_count: 0,
    sections: [
      {
        section_id: 1003,
        section_no: '1',
        instructor_name: 'สมหญิง สมมติ',
        day_of_week: 2,
        start_time: '09:00',
        end_time: '12:00',
      },
    ],
  },
  {
    course_id: 103,
    code: 'MTH451',
    name_th: 'คณิตศาสตร์การเงิน',
    name_en: null,
    department: 'MTH',
    credits: 3,
    average_rating: null,
    review_count: 0,
    sections: [
      {
        section_id: 1004,
        section_no: '1',
        instructor_name: null,
        day_of_week: 5,
        start_time: '17:00',
        end_time: '20:00',
      },
    ],
  },
]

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
    const limit = Number(query.get('limit') ?? 20)
    const offset = Number(query.get('offset') ?? 0)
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
