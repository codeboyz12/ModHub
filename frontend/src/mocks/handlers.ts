import { HttpResponse, http } from 'msw'
import { searchHandlers } from './search.ts'

export const handlers = [
  http.get('*/api/health', () =>
    HttpResponse.json({
      status: 'ok',
      db: 'ok',
      version: 'mock',
    }),
  ),
  ...searchHandlers,
]

