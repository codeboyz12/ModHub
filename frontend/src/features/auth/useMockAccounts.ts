import { useQuery } from '@tanstack/react-query'
import { api, type components } from '../../shared/api/index.ts'

export type MockAccount = components['schemas']['MockAccount']

export const MOCK_ACCOUNTS_QUERY_KEY = ['auth', 'mock', 'accounts'] as const

async function fetchMockAccounts(): Promise<MockAccount[]> {
  const { data } = await api.GET('/auth/mock/accounts')
  return data?.items ?? []
}

export function useMockAccounts(enabled = true) {
  return useQuery({
    queryKey: MOCK_ACCOUNTS_QUERY_KEY,
    queryFn: fetchMockAccounts,
    enabled,
    retry: false,
  })
}
