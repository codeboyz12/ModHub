import { HttpResponse, http } from 'msw'
import type { components } from '../shared/api/index.ts'

type CourseDetail = components['schemas']['CourseDetail']
type Problem = components['schemas']['Problem']

const POSITIVE_INT = /^[1-9]\d*$/

// Invented Mathematics department courses and instructors matching src/mocks/search.ts IDs.
export const mockCourses: CourseDetail[] = [
  {
    course_id: 101,
    code: 'MTH335',
    name_th: 'สถิติประยุกต์',
    name_en: 'Applied Statistics',
    department: 'MTH',
    credits: 3,
    average_rating: 4.5,
    review_count: 12,
    detail:
      'การวิเคราะห์ข้อมูลเชิงสถิติ การประมาณค่า การทดสอบสมมติฐาน และแบบจำลองการถดถอยเชิงเส้นสำหรับงานประยุกต์ทางวิทยาศาสตร์\n\nเหมาะสำหรับนักศึกษาที่ต้องการนำสถิติไปใช้วิเคราะห์ข้อมูลการทดลองและโครงงานวิจัย โดยเน้นการตีความผลลัพธ์จากข้อมูลจริง',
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
    detail:
      'พื้นฐานกราฟ ต้นไม้ กราฟเชิงระนาบ การระบายสีกราฟ และการประยุกต์ใช้กับปัญหาเครือข่าย',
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
    detail: null,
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

function problemResponse(problem: Problem) {
  return HttpResponse.json<Problem>(problem, {
    status: problem.status,
    headers: { 'Content-Type': 'application/problem+json' },
  })
}

export const courseHandlers = [
  http.get<{ courseId: string }, never, CourseDetail | Problem>(
    '*/api/courses/:courseId',
    ({ params, request }) => {
      const rawId = params.courseId
      const instance = new URL(request.url).pathname

      if (!POSITIVE_INT.test(rawId)) {
        return problemResponse({
          type: 'about:blank',
          title: 'Bad Request',
          status: 400,
          detail: 'One or more parameters are invalid.',
          instance,
          code: 'validation_error',
          invalid_params: [
            {
              name: 'course_id',
              in: 'path',
              reason: 'must be a positive integer',
            },
          ],
        })
      }

      const courseId = Number(rawId)
      const course = mockCourses.find((item) => item.course_id === courseId)
      if (!course) {
        return problemResponse({
          type: 'about:blank',
          title: 'Not Found',
          status: 404,
          detail: 'Course not found.',
          instance,
          code: 'course_not_found',
        })
      }

      return HttpResponse.json<CourseDetail>(course)
    },
  ),
]
