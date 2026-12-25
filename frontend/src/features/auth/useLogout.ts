import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../shared/api/index.ts'
import { CURRENT_USER_QUERY_KEY } from './useCurrentUser.ts'

async function logout(): Promise<void> {
  await api.POST('/auth/logout')
}

function isCurrentUserQuery(queryKey: readonly unknown[]): boolean {
  return (
    queryKey.length === CURRENT_USER_QUERY_KEY.length &&
    queryKey[0] === CURRENT_USER_QUERY_KEY[0] &&
    queryKey[1] === CURRENT_USER_QUERY_KEY[1]
  )
}

export function useLogout() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: logout,
    onSuccess: async () => {
      // Wait for cancellation (and its default revert) before clearing the user,
      // otherwise a cancelled /auth/me refetch can restore the previous user after setQueryData(null).
      await queryClient.cancelQueries()
      // Keep the ['auth', 'me'] entry attached so mounted observers like AppShell update immediately.
      queryClient.setQueryData(CURRENT_USER_QUERY_KEY, null)
      // Reset all other cached queries (SCRUM-16 design §2) so active pages like /search refetch.
      void queryClient.resetQueries({
        predicate: (query) => !isCurrentUserQuery(query.queryKey),
      })
    },
  })
}
