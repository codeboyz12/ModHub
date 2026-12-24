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
    ['MTH', { dept: ['MTH'] }],
    ['จันทร์', { day: [1] }],
    ['บ่าย (12:30 - 16:30)', { time: ['12:30-16:30'] }],
    ['เย็น (16:30 เป็นต้นไป)', { time: ['16:30-23:59'] }],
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
    expect(router.state.location.search).toEqual({ day: [1] })
    expect(screen.getByRole('button', { name: 'เอาตัวกรอง จันทร์ ออก' })).toBeInTheDocument()
  })

  it('puts two values of one filter in the URL and shows a tag for each', async () => {
    const router = await openFilters('/search')
    click('พุธ')
    click('จันทร์')
    click('บันทึก')
    await waitFor(() => expect(router.state.location.search).toEqual({ day: [1, 3] }))
    click('เอาตัวกรอง จันทร์ ออก')
    await waitFor(() => expect(router.state.location.search).toEqual({ day: [3] }))
    expect(screen.getByRole('button', { name: 'เอาตัวกรอง พุธ ออก' })).toBeInTheDocument()
  })

  it('removes a choice on a second click, and every choice of a filter with ทั้งหมด', async () => {
    await openFilters('/search?day=1&day=2&day=3')
    const pressed = () =>
      within(screen.getByRole('group', { name: 'วันที่เรียน' }))
        .getAllByRole('button', { pressed: true })
        .map((chip) => chip.textContent)
    expect(pressed()).toEqual(['จันทร์', 'อังคาร', 'พุธ'])
    click('อังคาร')
    expect(pressed()).toEqual(['จันทร์', 'พุธ'])
    fireEvent.click(
      within(screen.getByRole('group', { name: 'วันที่เรียน' })).getByRole('button', {
        name: 'ทั้งหมด',
      }),
    )
    expect(pressed()).toEqual(['ทั้งหมด'])
  })

  it('finds the courses that match any of the chosen days', async () => {
    await renderApp('/search?day=2&day=5')
    expect(await screen.findByText('พบ 2 วิชา')).toBeInTheDocument()
  })

  it('sends the keyword and every filter together', async () => {
    let sent = ''
    server.use(
      http.get('*/api/courses/search', ({ request }) => {
        sent = decodeURIComponent(new URL(request.url).search)
        return HttpResponse.json({ items: [], total: 0, limit: 20, offset: 0 })
      }),
    )
    await renderApp('/search?q=graph&dept=MTH&day=2&day=4&time=08:30-12:30')
    await waitFor(() =>
      expect(sent).toBe('?q=graph&dept=MTH&day=2&day=4&time=08:30-12:30'),
    )
  })

  it('removes one filter, then all of them, and keeps the keyword', async () => {
    const router = await renderApp('/search?q=graph&dept=MTH&day=2&time=08:30-12:30')
    click('เอาตัวกรอง อังคาร ออก')
    await waitFor(() =>
      expect(router.state.location.search).toEqual({
        q: 'graph',
        dept: ['MTH'],
        time: ['08:30-12:30'],
      }),
    )
    click('ตัวกรอง')
    click('ล้างทั้งหมด')
    click('บันทึก')
    await waitFor(() => expect(router.state.location.search).toEqual({ q: 'graph' }))
    expect(screen.queryByRole('group', { name: 'ตัวกรองที่เลือก' })).not.toBeInTheDocument()
  })

  it('ignores filter values it does not offer', async () => {
    await renderApp('/search?q=graph&day=9&day=2&time=morning')
    expect(await screen.findByText('พบ 1 วิชา')).toBeInTheDocument()
    const tags = within(screen.getByRole('group', { name: 'ตัวกรองที่เลือก' }))
    expect(tags.getAllByRole('button')).toHaveLength(1)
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
