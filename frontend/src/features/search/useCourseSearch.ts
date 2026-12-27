import { useQuery } from '@tanstack/react-query'
import { api } from '../../shared/api/index.ts'
import type { CourseSearchParams } from './searchParams.ts'

const POSITIVE_INT = /^[1-9]\d*$/

/** Reads `offset` from the page URL; page 1 (0) and invalid values are omitted. */
export function parseOffset(value: unknown): number | undefined {
  if (value == null) {
    return undefined
  }
  const text = String(value).trim()
  if (!POSITIVE_INT.test(text)) {
    return undefined
  }
  const parsed = Number(text)
  return Number.isSafeInteger(parsed) ? parsed : undefined
}

export function useCourseSearch(params: CourseSearchParams, offset = 0) {
  const query = offset > 0 ? { ...params, offset } : params

  return useQuery({
    queryKey: ['courses', 'search', query],
    retry: false,
    queryFn: async ({ signal }) => {
      const { data } = await api.GET('/courses/search', { params: { query }, signal })
      if (!data) {
        throw new Error('The course search returned no body')
      }
      return data
    },
  })
}
