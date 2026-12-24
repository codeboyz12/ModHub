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
    onSuccess: () => {
      // Cancel in-flight reads so stale responses cannot repopulate signed-in data.
      void queryClient.cancelQueries()
      // Remove all other cached queries (SCRUM-16 design §2) while keeping the
      // ['auth', 'me'] entry attached so mounted observers like AppShell update immediately.
      queryClient.removeQueries({
        predicate: (query) => !isCurrentUserQuery(query.queryKey),
      })
      queryClient.setQueryData(CURRENT_USER_QUERY_KEY, null)
    },
  })
}
