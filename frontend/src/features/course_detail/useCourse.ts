import { useQuery } from '@tanstack/react-query'
import { ApiError, api } from '../../shared/api/index.ts'

const POSITIVE_INT = /^[1-9]\d*$/

export function parseCourseId(courseId: string): number | null {
  if (!POSITIVE_INT.test(courseId)) {
    return null
  }
  const parsed = Number(courseId)
  return Number.isSafeInteger(parsed) ? parsed : null
}

export function isCourseNotFound(error: unknown): boolean {
  if (!(error instanceof ApiError)) {
    return false
  }
  return (
    error.status === 404 ||
    error.status === 400 ||
    error.problem.code === 'course_not_found' ||
    error.problem.code === 'validation_error'
  )
}

export function useCourse(courseId: string) {
  const parsedId = parseCourseId(courseId)

  const query = useQuery({
    queryKey: ['courses', 'detail', parsedId],
    enabled: parsedId !== null,
    retry: false,
    queryFn: async ({ signal }) => {
      if (parsedId === null) {
        throw new Error('Invalid course id')
      }
      const { data } = await api.GET('/courses/{course_id}', {
        params: { path: { course_id: parsedId } },
        signal,
      })
      if (!data) {
        throw new Error('The course detail endpoint returned no body')
      }
      return data
    },
  })

  return {
    ...query,
    isInvalidId: parsedId === null,
  }
}
