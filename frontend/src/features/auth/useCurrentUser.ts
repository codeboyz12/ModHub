import { useQuery } from '@tanstack/react-query'
import { ApiError, api, type components } from '../../shared/api/index.ts'

export type CurrentUser = components['schemas']['CurrentUser']
export type Role = components['schemas']['Role']

export const CURRENT_USER_QUERY_KEY = ['auth', 'me'] as const

async function fetchCurrentUser(): Promise<CurrentUser | null> {
  try {
    const { data } = await api.GET('/auth/me')
    return data ?? null
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      return null
    }
    throw err
  }
}

export function useCurrentUser() {
  return useQuery({
    queryKey: CURRENT_USER_QUERY_KEY,
    queryFn: fetchCurrentUser,
    retry: false,
  })
}
