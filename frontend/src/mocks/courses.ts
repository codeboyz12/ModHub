import { HttpResponse, http } from 'msw'
import type { components } from '../shared/api/index.ts'

type CourseDetail = components['schemas']['CourseDetail']
type Problem = components['schemas']['Problem']

const POSITIVE_INT = /^[1-9]\d*$/

type MockCourseSeed = readonly [
  code: string,
  nameTh: string,
  nameEn: string,
  instructor: string,
  day: number,
  start: string,
  end: string,
]

// Extra Mathematics electives (days 1, 3, 4 only) so dev:mock spans two pages
// without affecting filter tests that query day 2 or day 5.
const extraCourseSeeds: readonly MockCourseSeed[] = [
  ['MTH211', 'พีชคณิตเชิงเส้นประยุกต์', 'Applied Linear Algebra', 'วิชัย สมมติ', 1, '09:00', '12:00'],
  ['MTH224', 'การวิเคราะห์เชิงตัวเลข', 'Numerical Analysis', 'สุภา ตัวอย่าง', 3, '09:00', '12:00'],
  ['MTH232', 'ความน่าจะเป็นเบื้องต้น', 'Introduction to Probability', 'สมชาย ตัวอย่าง', 4, '09:00', '12:00'],
  ['MTH241', 'สมการเชิงอนุพันธ์ประยุกต์', 'Applied Differential Equations', 'กิตติ ทดสอบ', 1, '13:00', '16:00'],
  ['MTH252', 'คณิตศาสตร์ไม่ต่อเนื่อง', 'Discrete Mathematics', 'นภา สมมติ', 3, '13:00', '16:00'],
  ['MTH311', 'ทฤษฎีจำนวนเบื้องต้น', 'Elementary Number Theory', 'วิชัย สมมติ', 4, '13:00', '16:00'],
  ['MTH314', 'พีชคณิตนามธรรม', 'Abstract Algebra', 'สุภา ตัวอย่าง', 1, '17:00', '20:00'],
  ['MTH321', 'การวิเคราะห์เชิงจริง', 'Real Analysis', 'สมหญิง สมมติ', 3, '17:00', '20:00'],
  ['MTH326', 'การวิเคราะห์เชิงซ้อน', 'Complex Analysis', 'กิตติ ทดสอบ', 4, '17:00', '20:00'],
  ['MTH332', 'การออกแบบการทดลอง', 'Experimental Design', 'สมชาย ตัวอย่าง', 1, '09:00', '12:00'],
  ['MTH338', 'การวิเคราะห์การถดถอย', 'Regression Analysis', 'นภา สมมติ', 3, '09:00', '12:00'],
  ['MTH344', 'การหาค่าเหมาะที่สุดเชิงเส้น', 'Linear Optimization', 'วิชัย สมมติ', 4, '09:00', '12:00'],
  ['MTH348', 'ทฤษฎีเกมเบื้องต้น', 'Introduction to Game Theory', 'สุภา ตัวอย่าง', 1, '13:00', '16:00'],
  ['MTH355', 'คณิตศาสตร์สำหรับการเรียนรู้ของเครื่อง', 'Mathematics for Machine Learning', 'กิตติ ทดสอบ', 3, '13:00', '16:00'],
  ['MTH362', 'การจำลองระบบเชิงสุ่ม', 'Stochastic Simulation', 'นภา สมมติ', 4, '13:00', '16:00'],
  ['MTH412', 'ทฤษฎีรหัสเบื้องต้น', 'Introduction to Coding Theory', 'วิชัย สมมติ', 1, '17:00', '20:00'],
  ['MTH421', 'ทอพอโลยีเบื้องต้น', 'Introduction to Topology', 'สุภา ตัวอย่าง', 3, '17:00', '20:00'],
  ['MTH431', 'อนุกรมเวลาและการพยากรณ์', 'Time Series and Forecasting', 'สมชาย ตัวอย่าง', 4, '17:00', '20:00'],
  ['MTH436', 'สถิติหลายตัวแปร', 'Multivariate Statistics', 'สมหญิง สมมติ', 1, '09:00', '12:00'],
  ['MTH442', 'คณิตศาสตร์ประกันภัย', 'Actuarial Mathematics', 'กิตติ ทดสอบ', 3, '09:00', '12:00'],
  ['MTH446', 'การหาค่าเหมาะที่สุดไม่เชิงเส้น', 'Nonlinear Optimization', 'นภา สมมติ', 4, '09:00', '12:00'],
  ['MTH461', 'วิทยาการเข้ารหัสเชิงคณิตศาสตร์', 'Mathematical Cryptography', 'วิชัย สมมติ', 1, '13:00', '16:00'],
]

const extraCourses: CourseDetail[] = extraCourseSeeds.map(
  ([code, nameTh, nameEn, instructor, day, start, end], index) => ({
    course_id: 104 + index,
    code,
    name_th: nameTh,
    name_en: nameEn,
    department: 'MTH',
    credits: 3,
    average_rating: null,
    review_count: 0,
    detail: `เนื้อหาและแบบฝึกหัดวิชา${nameTh} สำหรับนักศึกษาที่สนใจวิชาเลือกภาควิชาคณิตศาสตร์`,
    sections: [
      {
        section_id: 1005 + index,
        section_no: '1',
        instructor_name: instructor,
        day_of_week: day,
        start_time: start,
        end_time: end,
      },
    ],
  }),
)

// Invented Mathematics department courses and instructors shared by course detail and search mocks.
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
  ...extraCourses,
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
