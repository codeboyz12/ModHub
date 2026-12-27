import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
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
    expect(router.state.location.search).toEqual({ filters: 1 })
    click('บันทึก')
    await waitFor(() => expect(router.state.location.search).toEqual(search))
    expect(screen.getByRole('button', { name: `เอาตัวกรอง ${name} ออก` })).toBeInTheDocument()
  })

  it('drops the choices when going back', async () => {
    const router = await openFilters('/search?day=1')
    click('อังคาร')
    click('กลับ')
    expect(await screen.findByRole('button', { name: 'เอาตัวกรอง จันทร์ ออก' })).toBeInTheDocument()
    expect(router.state.location.search).toEqual({ day: [1] })
  })

  it('closes with the browser back button, and keeps the search and the typed text', async () => {
    const router = await renderApp('/search?q=graph&day=1')
    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'algebra' } })
    click('ตัวกรอง')
    fireEvent.click(await screen.findByRole('button', { name: 'อังคาร' }))
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument()

    act(() => router.history.back())
    expect(await screen.findByRole('textbox')).toHaveValue('algebra')
    expect(screen.queryByRole('button', { name: 'บันทึก' })).not.toBeInTheDocument()
    expect(router.state.location.search).toEqual({ q: 'graph', day: [1] })
  })

  it('goes back to the earlier results after a save, not to the filter screen', async () => {
    const router = await openFilters('/search?day=1')
    click('อังคาร')
    click('บันทึก')
    await waitFor(() => expect(router.state.location.search).toEqual({ day: [1, 2] }))
    act(() => router.history.back())
    await waitFor(() => expect(router.state.location.search).toEqual({ day: [1] }))
    expect(screen.queryByRole('button', { name: 'บันทึก' })).not.toBeInTheDocument()
  })

  it('closes a filter screen that was opened from a link', async () => {
    const router = await renderApp('/search?day=1&filters=1')
    click('กลับ')
    expect(await screen.findByRole('textbox')).toBeInTheDocument()
    expect(router.state.location.search).toEqual({ day: [1] })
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
    fireEvent.click(await screen.findByRole('button', { name: 'ล้างทั้งหมด' }))
    click('บันทึก')
    await waitFor(() => expect(router.state.location.search).toEqual({ q: 'graph' }))
    expect(screen.queryByRole('group', { name: 'ตัวกรองที่เลือก' })).not.toBeInTheDocument()
  })

  describe('time ranges', () => {
    const range = (number: number) =>
      within(screen.getByRole('group', { name: `ช่วงเวลาที่ ${number}` }))
    const choose = (number: number, name: string, time: string) =>
      fireEvent.change(range(number).getByRole('combobox', { name }), { target: { value: time } })

    it('SCRUM-21 R16: joins Morning and Afternoon into one range that finds a class across noon', async () => {
      const sent: string[][] = []
      server.use(
        http.get('*/api/courses/search', ({ request }) => {
          sent.push(new URL(request.url).searchParams.getAll('time'))
          return HttpResponse.json({ items: [], total: 0, limit: 20, offset: 0 })
        }),
      )
      const router = await openFilters('/search')
      click('เช้า (08:30 - 12:30)')
      click('บ่าย (12:30 - 16:30)')
      expect(range(1).getByRole('combobox', { name: 'ตั้งแต่' })).toHaveValue('08:30')
      expect(range(1).getByRole('combobox', { name: 'ถึง' })).toHaveValue('16:30')
      expect(screen.queryByRole('group', { name: 'ช่วงเวลาที่ 2' })).not.toBeInTheDocument()

      click('บันทึก')
      await waitFor(() => expect(router.state.location.search).toEqual({ time: ['08:30-16:30'] }))
      await waitFor(() => expect(sent.at(-1)).toEqual(['08:30-16:30']))
      expect(screen.getByRole('button', { name: 'เอาตัวกรอง 08:30 - 16:30 ออก' })).toBeInTheDocument()
    })

    it('SCRUM-21 R16: keeps Morning and Evening apart, and removes one of them', async () => {
      const router = await openFilters('/search')
      click('เย็น (16:30 เป็นต้นไป)')
      click('เช้า (08:30 - 12:30)')
      expect(range(2).getByRole('combobox', { name: 'ตั้งแต่' })).toHaveValue('16:30')
      click('ลบช่วงเวลา เช้า (08:30 - 12:30)')
      click('บันทึก')
      await waitFor(() => expect(router.state.location.search).toEqual({ time: ['16:30-23:59'] }))
    })

    it('SCRUM-21 R17: puts a changed start in the URL and the request', async () => {
      let sent = ''
      server.use(
        http.get('*/api/courses/search', ({ request }) => {
          sent = new URL(request.url).searchParams.getAll('time').join()
          return HttpResponse.json({ items: [], total: 0, limit: 20, offset: 0 })
        }),
      )
      const router = await openFilters('/search?time=08:30-12:30')
      choose(1, 'ตั้งแต่', '08:00')
      expect(screen.getByRole('button', { name: 'เช้า (08:30 - 12:30)' })).toHaveAttribute(
        'aria-pressed',
        'true',
      )
      click('บันทึก')
      await waitFor(() => expect(router.state.location.search).toEqual({ time: ['08:00-12:30'] }))
      await waitFor(() => expect(sent).toBe('08:00-12:30'))
    })

    it('SCRUM-21 R17: shows a time from the URL that is not on a half hour', async () => {
      await openFilters('/search?time=09:10-12:00')
      expect(range(1).getByRole('combobox', { name: 'ตั้งแต่' })).toHaveValue('09:10')
    })
  })

  it('ignores filter values it does not offer', async () => {
    await renderApp('/search?q=graph&day=9&day=2&time=morning')
    expect(await screen.findByText('พบ 1 วิชา')).toBeInTheDocument()
    const tags = within(screen.getByRole('group', { name: 'ตัวกรองที่เลือก' }))
    expect(tags.getAllByRole('button')).toHaveLength(1)
  })

  it('drops a department and cuts a keyword that are longer than the contract allows', async () => {
    let sent = new URLSearchParams()
    server.use(
      http.get('*/api/courses/search', ({ request }) => {
        sent = new URL(request.url).searchParams
        return HttpResponse.json({ items: [], total: 0, limit: 20, offset: 0 })
      }),
    )
    const longest = 'A'.repeat(32)
    await renderApp(`/search?q=${'q'.repeat(301)}&dept=${longest}&dept=${longest}B`)
    await waitFor(() => expect(sent.getAll('dept')).toEqual([longest]))
    expect(sent.get('q')).toHaveLength(300)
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
