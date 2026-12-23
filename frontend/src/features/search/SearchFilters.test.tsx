import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { server } from '../../mocks/server.ts'
import { renderApp } from '../../test/renderApp.tsx'

const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))

async function openFilters(path: string) {
  const router = await renderApp(path)
  click('ตัวกรอง')
  await screen.findByRole('button', { name: 'MTH' })
  return router
}

describe('SearchFilters', () => {
  it.each([
    ['MTH', { dept: 'MTH' }],
    ['จันทร์', { day: 1 }],
    ['บ่าย (12:30 - 16:30)', { time: '12:30-16:30' }],
    ['เย็น (16:30 เป็นต้นไป)', { time: '16:30-23:59' }],
  ])('puts the choice %s in the URL on save', async (name, search) => {
    const router = await openFilters('/search')
    click(name)
    expect(screen.getByRole('button', { name })).toHaveAttribute('aria-pressed', 'true')
    expect(router.state.location.search).toEqual({})
    click('บันทึก')
    await waitFor(() => expect(router.state.location.search).toEqual(search))
    expect(screen.getByRole('button', { name: `เอาตัวกรอง ${name} ออก` })).toBeInTheDocument()
  })

  it('drops the choices when going back', async () => {
    const router = await openFilters('/search?day=1')
    click('อังคาร')
    click('กลับ')
    expect(router.state.location.search).toEqual({ day: 1 })
    expect(screen.getByRole('button', { name: 'เอาตัวกรอง จันทร์ ออก' })).toBeInTheDocument()
  })

  it('keeps one choice per filter and removes it on a second click', async () => {
    await openFilters('/search?day=1')
    const chip = (name: string) => screen.getByRole('button', { name })
    click('อังคาร')
    expect(chip('อังคาร')).toHaveAttribute('aria-pressed', 'true')
    expect(chip('จันทร์')).toHaveAttribute('aria-pressed', 'false')
    click('อังคาร')
    expect(chip('อังคาร')).toHaveAttribute('aria-pressed', 'false')
  })

  it('sends the keyword and every filter together', async () => {
    let sent: Record<string, string> = {}
    server.use(
      http.get('*/api/courses/search', ({ request }) => {
        sent = Object.fromEntries(new URL(request.url).searchParams)
        return HttpResponse.json({ items: [], total: 0, limit: 20, offset: 0 })
      }),
    )
    await renderApp('/search?q=graph&dept=MTH&day=2&time=08:30-12:30')
    await waitFor(() =>
      expect(sent).toEqual({ q: 'graph', dept: 'MTH', day: '2', time: '08:30-12:30' }),
    )
  })

  it('removes one filter, then all of them, and keeps the keyword', async () => {
    const router = await renderApp('/search?q=graph&dept=MTH&day=2&time=08:30-12:30')
    click('เอาตัวกรอง อังคาร ออก')
    await waitFor(() =>
      expect(router.state.location.search).toEqual({
        q: 'graph',
        dept: 'MTH',
        time: '08:30-12:30',
      }),
    )
    click('ตัวกรอง')
    click('ล้างทั้งหมด')
    click('บันทึก')
    await waitFor(() => expect(router.state.location.search).toEqual({ q: 'graph' }))
    expect(screen.queryByRole('group', { name: 'ตัวกรองที่เลือก' })).not.toBeInTheDocument()
  })

  it('ignores filter values it does not offer', async () => {
    await renderApp('/search?q=graph&day=9&time=morning')
    expect(await screen.findByText('พบ 1 วิชา')).toBeInTheDocument()
    expect(screen.queryByRole('group', { name: 'ตัวกรองที่เลือก' })).not.toBeInTheDocument()
  })

  it('offers a retry when the departments do not load', async () => {
    server.use(
      http.get('*/api/courses/departments', () => new HttpResponse(null, { status: 500 }), {
        once: true,
      }),
    )
    await renderApp('/search')
    click('ตัวกรอง')
    fireEvent.click(within(await screen.findByRole('alert')).getByRole('button'))
    expect(await screen.findByRole('button', { name: 'MTH' })).toBeInTheDocument()
  })
})
