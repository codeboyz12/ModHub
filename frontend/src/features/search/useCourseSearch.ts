import { useQuery } from '@tanstack/react-query'
import { api } from '../../shared/api/index.ts'
import type { CourseSearchParams } from './searchParams.ts'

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
