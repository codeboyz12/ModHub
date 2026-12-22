import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { server } from '../../mocks/server.ts'
import { ApiError, api } from './index.ts'

describe('api client', () => {
  it('returns parsed data for a 200 response', async () => {
    const result = await api.GET('/health')
    expect(result.data).toEqual({
      status: 'ok',
      db: 'ok',
      version: 'mock',
    })
  })

  it('throws ApiError carrying the Problem document on non-2xx responses', async () => {
    const problem = {
      type: 'about:blank',
      title: 'Unauthorized',
      status: 401,
      detail: 'Authentication required.',
      instance: '/api/auth/me',
      code: 'not_authenticated',
    }
    server.use(
      http.get('*/api/auth/me', () =>
        HttpResponse.json(problem, {
          status: 401,
          headers: { 'Content-Type': 'application/problem+json' },
        }),
      ),
    )

    await expect(api.GET('/auth/me')).rejects.toMatchObject({
      name: 'ApiError',
      status: 401,
      problem,
    })
  })

  it('synthesizes a Problem document when an error body is not JSON', async () => {
    server.use(
      http.get(
        '*/api/health',
        () => new HttpResponse('Bad Gateway', { status: 502, statusText: 'Bad Gateway' }),
      ),
    )

    try {
      await api.GET('/health')
      expect.unreachable('Expected ApiError to be thrown')
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError)
      const apiError = err as ApiError
      expect(apiError.status).toBe(502)
      expect(apiError.problem).toEqual({
        type: 'about:blank',
        title: 'Bad Gateway',
        status: 502,
        code: 'internal_error',
        instance: '/api/health',
      })
    }
  })
})

