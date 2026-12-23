import { useQuery } from '@tanstack/react-query'
import { api } from '../../shared/api/index.ts'

export function useDepartments() {
  return useQuery({
    queryKey: ['courses', 'departments'],
    queryFn: async ({ signal }) => {
      const { data } = await api.GET('/courses/departments', { signal })
      if (!data) {
        throw new Error('The department list returned no body')
      }
      return data.items
    },
    // Departments change only when courses are imported.
    staleTime: Infinity,
  })
}
