import { useQuery } from '@tanstack/react-query'
import { api } from '../../shared/api/index.ts'

export type CourseSearchParams = {
  q?: string
}

/** Reads the search from the page URL. `?q=335` arrives as a number, so it is turned back into text. */
export function parseSearchParams(raw: Record<string, unknown>): CourseSearchParams {
  const q = raw.q == null ? '' : String(raw.q).trim()
  return q ? { q } : {}
}

export function useCourseSearch(params: CourseSearchParams) {
  return useQuery({
    queryKey: ['courses', 'search', params],
    queryFn: async ({ signal }) => {
      const { data } = await api.GET('/courses/search', { params: { query: params }, signal })
      if (!data) {
        throw new Error('The course search returned no body')
      }
      return data
    },
  })
}
