import { describe, expect, it } from 'vitest';
import { formatDueDate, fromDateTimeLocal, toDateTimeLocal } from './dates';

/**
 * These run in whatever zone the machine is in, so they assert instants and
 * shapes rather than formatted strings, which are locale dependent.
 */
describe('dates', () => {
  it('round-trips an ISO instant through a datetime-local value', () => {
    const iso = new Date(Date.UTC(2026, 8, 7, 12, 0, 0)).toISOString();

    const local = toDateTimeLocal(iso);
    expect(local).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/);

    const back = fromDateTimeLocal(local);
    expect(back).not.toBeNull();
    // `datetime-local` has minute precision; the instant survives regardless.
    expect(new Date(back as string).getTime()).toBe(new Date(iso).getTime());
  });

  it('renders a datetime-local value in the local clock', () => {
    const date = new Date(2026, 8, 7, 9, 5);

    expect(toDateTimeLocal(date.toISOString())).toBe('2026-09-07T09:05');
  });

  it('treats an empty or unparsable value as no date', () => {
    expect(toDateTimeLocal(null)).toBe('');
    expect(toDateTimeLocal('not a date')).toBe('');
    expect(fromDateTimeLocal('')).toBeNull();
    expect(fromDateTimeLocal('not a date')).toBeNull();
  });

  it('formats a due date only when there is one', () => {
    expect(formatDueDate(null)).toBeNull();
    expect(formatDueDate('')).toBeNull();
    expect(formatDueDate('not a date')).toBeNull();

    const formatted = formatDueDate(new Date(Date.UTC(2026, 8, 7, 12, 0, 0)).toISOString());
    expect(formatted).toEqual(expect.any(String));
    expect(formatted).not.toBe('');
  });
});
