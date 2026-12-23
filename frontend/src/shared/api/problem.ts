import type { components } from './schema.d.ts'

export type Problem = components['schemas']['Problem']

export class ApiError extends Error {
  readonly status: number
  readonly problem: Problem

  constructor(status: number, problem: Problem) {
    super(problem.detail ?? problem.title)
    this.name = 'ApiError'
    this.status = status
    this.problem = problem
  }
}

export function isProblem(value: unknown): value is Problem {
  if (typeof value !== 'object' || value === null) {
    return false
  }
  const record = value as Record<string, unknown>
  return (
    typeof record.type === 'string' &&
    typeof record.title === 'string' &&
    typeof record.status === 'number' &&
    typeof record.code === 'string'
  )
}

export function toProblem(status: number, title: string, instance: string): Problem {
  return {
    type: 'about:blank',
    title,
    status,
    // `http_error` is a frontend-defined fallback code (not in openapi.yaml)
    // used when a non-JSON 4xx response has no Problem body.
    code: status >= 500 ? 'internal_error' : 'http_error',
    instance,
  }
}

