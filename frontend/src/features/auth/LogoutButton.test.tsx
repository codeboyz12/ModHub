import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { server } from '../../mocks/server.ts'
import { MOCK_USERS } from './handlers.ts'
import { LogoutButton } from './LogoutButton.tsx'
import { CURRENT_USER_QUERY_KEY } from './useCurrentUser.ts'

function renderLogoutButton(onLoggedOut?: () => void) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })
  queryClient.setQueryData(CURRENT_USER_QUERY_KEY, MOCK_USERS.student)
  queryClient.setQueryData(['courses', 'search'], { items: ['cached'] })

  render(
    <QueryClientProvider client={queryClient}>
      <LogoutButton onLoggedOut={onLoggedOut} />
    </QueryClientProvider>,
  )

  return { queryClient }
}

describe('LogoutButton (SCRUM-16 R14)', () => {
  afterEach(() => {
    window.sessionStorage.clear()
  })

  it('posts to /auth/logout, clears stored role and account, clears query cache, and notifies caller', async () => {
    window.sessionStorage.setItem('modhub_mock_role', 'student')
    window.sessionStorage.setItem('modhub_mock_account_id', 'student1')
    let called = false
    server.use(
      http.post('*/api/auth/logout', () => {
        called = true
        window.sessionStorage.removeItem('modhub_mock_role')
        window.sessionStorage.removeItem('modhub_mock_account_id')
        return new Response(null, { status: 204 })
      }),
    )

    const onLoggedOut = vi.fn()
    const { queryClient } = renderLogoutButton(onLoggedOut)

    fireEvent.click(screen.getByRole('button', { name: 'ออกจากระบบ' }))

    await waitFor(() => {
      expect(onLoggedOut).toHaveBeenCalledTimes(1)
    })
    expect(called).toBe(true)
    expect(window.sessionStorage.getItem('modhub_mock_role')).toBeNull()
    expect(window.sessionStorage.getItem('modhub_mock_account_id')).toBeNull()
    expect(queryClient.getQueryData(CURRENT_USER_QUERY_KEY)).toBeNull()
    expect(queryClient.getQueryData(['courses', 'search'])).toBeUndefined()
  })

  it('succeeds cleanly when the server returns 204 for an already-expired session', async () => {
    const onLoggedOut = vi.fn()
    const { queryClient } = renderLogoutButton(onLoggedOut)

    fireEvent.click(screen.getByRole('button', { name: 'ออกจากระบบ' }))

    await waitFor(() => {
      expect(onLoggedOut).toHaveBeenCalledTimes(1)
    })
    expect(queryClient.getQueryData(CURRENT_USER_QUERY_KEY)).toBeNull()
  })

  it('shows an error alert and preserves the signed-in user when logout fails', async () => {
    server.use(
      http.post('*/api/auth/logout', () =>
        HttpResponse.json(
          {
            type: 'about:blank',
            title: 'Internal Server Error',
            status: 500,
            detail: 'Unexpected error.',
            instance: '/api/auth/logout',
            code: 'internal_error',
          },
          {
            status: 500,
            headers: { 'Content-Type': 'application/problem+json' },
          },
        ),
      ),
    )

    const onLoggedOut = vi.fn()
    const { queryClient } = renderLogoutButton(onLoggedOut)

    fireEvent.click(screen.getByRole('button', { name: 'ออกจากระบบ' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'ออกจากระบบไม่สำเร็จ',
    )
    expect(onLoggedOut).not.toHaveBeenCalled()
    expect(queryClient.getQueryData(CURRENT_USER_QUERY_KEY)).toEqual(
      MOCK_USERS.student,
    )
  })
})
