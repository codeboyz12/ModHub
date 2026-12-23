import createClient, { type Middleware } from 'openapi-fetch'
import { ApiError, isProblem, toProblem } from './problem.ts'
import type { paths } from './schema.d.ts'

const problemErrorMiddleware: Middleware = {
  async onResponse({ request, response }) {
    if (response.ok) {
      return undefined
    }

    const cloned = response.clone()
    let parsed: unknown
    try {
      parsed = await cloned.json()
    } catch {
      parsed = null
    }

    const instance = new URL(request.url, 'http://localhost').pathname
    const problem = isProblem(parsed)
      ? parsed
      : toProblem(response.status, response.statusText || 'Request Failed', instance)

    throw new ApiError(response.status, problem)
  },
}

const baseUrl =
  typeof window !== 'undefined' && window.location.origin !== 'null'
    ? `${window.location.origin}/api`
    : '/api'

export const api = createClient<paths>({
  baseUrl,
  // Resolve globalThis.fetch dynamically so test interceptors (MSW) attached after import work.
  fetch: (input) => globalThis.fetch(input),
})
api.use(problemErrorMiddleware)

