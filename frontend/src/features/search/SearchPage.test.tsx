import { act, fireEvent, screen, waitFor } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { beforeEach, describe, expect, it } from 'vitest'
import { server } from '../../mocks/server.ts'
import { renderApp } from '../../test/renderApp.tsx'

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

const input = () => screen.getByRole('textbox', { name: 'คำค้นหา' })

function submit(text: string) {
  fireEvent.change(input(), { target: { value: text } })
  fireEvent.click(screen.getByRole('button', { name: 'ค้นหา' }))
}

describe('SearchPage', () => {
  it('sends q and puts it in the URL on submit, not while typing', async () => {
    const router = await renderApp('/search')
    await waitFor(() => expect(sentQueries).toEqual([null]))

    fireEvent.change(input(), { target: { value: 'สถิติ' } })
    expect(router.state.location.search).toEqual({})

    submit('  สถิติ  ')
    await waitFor(() => expect(sentQueries).toEqual([null, 'สถิติ']))
    expect(router.state.location.search).toEqual({ q: 'สถิติ' })
    expect(await screen.findByText('พบ 2 วิชา')).toBeInTheDocument()
  })

  it('restores the search from the URL', async () => {
    await renderApp(`/search?q=${encodeURIComponent('สถิติ')}`)
    expect(input()).toHaveValue('สถิติ')
    await waitFor(() => expect(sentQueries).toEqual(['สถิติ']))
  })

  it('accepts a search made of digits', async () => {
    await renderApp('/search?q=335')
    expect(input()).toHaveValue('335')
    await waitFor(() => expect(sentQueries).toEqual(['335']))
  })

  it('shows the earlier search after going back', async () => {
    const router = await renderApp('/search?q=graph')
    submit('algebra')
    await waitFor(() => expect(router.state.location.search).toEqual({ q: 'algebra' }))
    act(() => router.history.back())
    await waitFor(() => expect(input()).toHaveValue('graph'))
  })

  it('clears the search with the cancel button', async () => {
    const router = await renderApp('/search?q=graph')
    fireEvent.click(screen.getByRole('button', { name: 'ยกเลิก' }))
    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(input()).toHaveValue('')
    await waitFor(() => expect(sentQueries.at(-1)).toBeNull())
  })
})
