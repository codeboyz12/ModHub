import { describe, expect, it } from 'vitest'
import {
  changeRange,
  chosenPresets,
  endTimesAfter,
  isTimeRange,
  joinRanges,
  rangeLabel,
  togglePreset,
} from './timeRanges.ts'

const [MORNING, AFTERNOON, EVENING] = ['08:30-12:30', '12:30-16:30', '16:30-23:59']

describe('timeRanges', () => {
  it.each([
    ['touching', [AFTERNOON, MORNING], ['08:30-16:30']],
    ['overlapping', ['08:00-11:00', '10:00-14:00'], ['08:00-14:00']],
    ['one inside the other', ['08:00-16:00', '09:00-10:00'], ['08:00-16:00']],
    ['separate', [EVENING, MORNING], [MORNING, EVENING]],
    ['the same', [MORNING, MORNING], [MORNING]],
  ])('SCRUM-21 R16: joins ranges that are %s', (_, ranges, expected) => {
    expect(joinRanges(ranges)).toEqual(expected)
  })

  it('SCRUM-21 R16: removing a preset removes its range and keeps the other presets in it', () => {
    expect(togglePreset(['08:30-16:30'], MORNING)).toEqual([AFTERNOON])
    expect(togglePreset(['08:00-23:59'], AFTERNOON)).toEqual([MORNING, EVENING])
    expect(togglePreset(['08:00-13:00', EVENING], MORNING)).toEqual([EVENING])
  })

  it('SCRUM-21 R16: a preset is chosen only while its whole range is inside one range', () => {
    expect(chosenPresets(['08:00-16:30'])).toEqual([MORNING, AFTERNOON])
    expect(chosenPresets(['09:00-12:30'])).toEqual([])
  })

  it('SCRUM-21 R17: changes one end, keeps the end after the start and joins the result', () => {
    expect(changeRange([MORNING], MORNING, { start: '08:00' })).toEqual(['08:00-12:30'])
    expect(changeRange([MORNING], MORNING, { start: '13:00' })).toEqual(['13:00-13:30'])
    expect(changeRange([MORNING], MORNING, { start: '23:30' })).toEqual(['23:30-23:59'])
    expect(changeRange([MORNING, EVENING], MORNING, { end: '17:00' })).toEqual(['08:30-23:59'])
  })

  it('SCRUM-21 R17: offers only end times after the start, and 23:59 last', () => {
    expect(endTimesAfter('22:30')).toEqual(['23:00', '23:30', '23:59'])
  })

  it.each(['morning', '12:30-08:30', '09:00-09:00', '24:00-25:00', '9:00-12:00', '09:00', ''])(
    'does not accept %j as a range',
    (text) => {
      expect(isTimeRange(text)).toBe(false)
    },
  )

  it('names a range by its preset or by its times', () => {
    expect(rangeLabel(MORNING)).toBe('เช้า (08:30 - 12:30)')
    expect(rangeLabel('08:30-16:30')).toBe('08:30 - 16:30')
    expect(rangeLabel('12:30-23:59')).toBe('12:30 เป็นต้นไป')
  })
})
