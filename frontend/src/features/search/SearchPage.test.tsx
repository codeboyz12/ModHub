import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createMemoryHistory } from '@tanstack/react-router'
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { beforeEach, describe, expect, it } from 'vitest'
import { createAppRouter } from '../../app/router.tsx'
import { server } from '../../mocks/server.ts'

let sentQueries: (string | null)[]

beforeEach(() => {
  sentQueries = []
  server.use(
    http.get('*/api/courses/search', ({ request }) => {
      sentQueries.push(new URL(request.url).searchParams.get('q'))
      return HttpResponse.json({ items: [], total: sentQueries.length, limit: 20, offset: 0 })
    }),
  )
})

async function renderAt(path: string) {
  const router = createAppRouter(createMemoryHistory({ initialEntries: [path] }))
  await router.load()
  render(
    <QueryClientProvider client={new QueryClient()}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )
  return router
}

const input = () => screen.getByRole('textbox', { name: 'คำค้นหา' })

function submit(text: string) {
  fireEvent.change(input(), { target: { value: text } })
  fireEvent.click(screen.getByRole('button', { name: 'ค้นหา' }))
}

describe('SearchPage', () => {
  it('sends q and puts it in the URL on submit, not while typing', async () => {
    const router = await renderAt('/search')
    await waitFor(() => expect(sentQueries).toEqual([null]))

    fireEvent.change(input(), { target: { value: 'สถิติ' } })
    expect(router.state.location.search).toEqual({})

    submit('  สถิติ  ')
    await waitFor(() => expect(sentQueries).toEqual([null, 'สถิติ']))
    expect(router.state.location.search).toEqual({ q: 'สถิติ' })
    expect(await screen.findByText('พบ 2 วิชา')).toBeInTheDocument()
  })

  it('restores the search from the URL', async () => {
    await renderAt(`/search?q=${encodeURIComponent('สถิติ')}`)
    expect(input()).toHaveValue('สถิติ')
    await waitFor(() => expect(sentQueries).toEqual(['สถิติ']))
  })

  it('accepts a search made of digits', async () => {
    await renderAt('/search?q=335')
    expect(input()).toHaveValue('335')
    await waitFor(() => expect(sentQueries).toEqual(['335']))
  })

  it('shows the earlier search after going back', async () => {
    const router = await renderAt('/search?q=graph')
    submit('algebra')
    await waitFor(() => expect(router.state.location.search).toEqual({ q: 'algebra' }))
    act(() => router.history.back())
    await waitFor(() => expect(input()).toHaveValue('graph'))
  })

  it('clears the search with the cancel button', async () => {
    const router = await renderAt('/search?q=graph')
    fireEvent.click(screen.getByRole('button', { name: 'ยกเลิก' }))
    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(input()).toHaveValue('')
    await waitFor(() => expect(sentQueries.at(-1)).toBeNull())
  })
})
