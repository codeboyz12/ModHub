import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../shared/api/index.ts'
import type { CurrentUser } from './useCurrentUser.ts'

async function loginWithMockAccount(accountId: string): Promise<CurrentUser> {
  const { data } = await api.POST('/auth/mock/login', {
    body: { account_id: accountId },
  })
  if (!data) {
    throw new Error('Mock login did not return a user')
  }
  return data
}

export function useMockLogin() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: loginWithMockAccount,
    onSuccess: () => {
      // Search results depend on the signed-in user's programme (SCRUM-16 design §2).
      queryClient.clear()
    },
  })
}
