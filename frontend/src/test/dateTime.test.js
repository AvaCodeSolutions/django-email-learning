import { describe, it, expect } from 'vitest';
import { formatDateTime, fromDateTimeInputValue, supportedTimeZone, toDateTimeInputValue } from '../dateTime';

describe('formatDateTime', () => {
  it('shows the time in the given timezone and names it', () => {
    expect(formatDateTime('2026-08-20T09:00:00Z', 'Asia/Tokyo')).toBe('8/20/2026, 6:00:00 PM GMT+9');
    expect(formatDateTime('2026-08-20T20:00:00Z', 'Asia/Tokyo')).toBe('8/21/2026, 5:00:00 AM GMT+9');
  });

  it.each([undefined, '', 'Not/AZone'])('shows UTC, and says so, for the timezone %j', (timeZone) => {
    expect(formatDateTime('2026-08-20T09:00:00Z', timeZone)).toBe('8/20/2026, 9:00:00 AM UTC');
  });

  it('shows the empty text without a value, and the value itself when it is no date', () => {
    expect(formatDateTime(null, 'UTC')).toBe('-');
    expect(formatDateTime(null, 'UTC', 'Never')).toBe('Never');
    expect(formatDateTime('soon', 'UTC')).toBe('soon');
  });
});

describe('datetime-local values', () => {
  it.each([
    ['Europe/Amsterdam', '2026-07-01T12:00', '2026-07-01T10:00:00.000Z'],
    ['Europe/Amsterdam', '2026-12-01T12:00', '2026-12-01T11:00:00.000Z'],
    ['America/New_York', '2026-12-31T20:00', '2027-01-01T01:00:00.000Z'],
    ['Asia/Kolkata', '2026-07-01T00:00', '2026-06-30T18:30:00.000Z'],
    ['Pacific/Kiritimati', '2026-07-01T00:30', '2026-06-30T10:30:00.000Z'],
    ['UTC', '2026-07-01T00:00', '2026-07-01T00:00:00.000Z'],
  ])('convert both ways in %s', (timeZone, inputValue, iso) => {
    expect(fromDateTimeInputValue(inputValue, timeZone).toISOString()).toBe(iso);
    expect(toDateTimeInputValue(iso, timeZone)).toBe(inputValue);
  });

  it('move a time that is skipped when the clocks go forward on by an hour', () => {
    expect(fromDateTimeInputValue('2026-03-29T02:30', 'Europe/Amsterdam').toISOString()).toBe('2026-03-29T01:30:00.000Z');
  });

  it('take the first of a time that happens twice when the clocks go back', () => {
    expect(fromDateTimeInputValue('2026-10-25T02:30', 'Europe/Amsterdam').toISOString()).toBe('2026-10-25T00:30:00.000Z');
  });

  it.each([
    ['Europe/Amsterdam', '2026-03-29T01:59', '2026-03-29T00:59:00.000Z'],
    ['Europe/Amsterdam', '2026-03-29T03:00', '2026-03-29T01:00:00.000Z'],
    ['Europe/Amsterdam', '2026-10-25T03:00', '2026-10-25T02:00:00.000Z'],
    ['America/New_York', '2026-11-01T02:00', '2026-11-01T07:00:00.000Z'],
  ])('are exact around a clock change in %s at %s', (timeZone, inputValue, iso) => {
    expect(fromDateTimeInputValue(inputValue, timeZone).toISOString()).toBe(iso);
  });

  it('are empty or invalid without a value', () => {
    expect(toDateTimeInputValue('', 'UTC')).toBe('');
    expect(Number.isNaN(fromDateTimeInputValue('', 'UTC').getTime())).toBe(true);
  });
});

it('supportedTimeZone falls back to UTC for a name the browser does not know', () => {
  expect(supportedTimeZone('Europe/Amsterdam')).toBe('Europe/Amsterdam');
  expect(supportedTimeZone('Not/AZone')).toBe('UTC');
});
