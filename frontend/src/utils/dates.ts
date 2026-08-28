/** Helpers for moving between ISO-8601 strings (the API) and `datetime-local` inputs (the DOM). */

const DISPLAY_FORMAT = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
});

function parse(iso: string | null): Date | null {
  if (!iso) return null;
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? null : date;
}

/** `"2026-09-07T12:00:00"` -> `"7 Sept 2026, 12:00"` (locale dependent). */
export function formatDueDate(iso: string | null): string | null {
  const date = parse(iso);
  return date === null ? null : DISPLAY_FORMAT.format(date);
}

/** ISO string -> the `YYYY-MM-DDTHH:mm` local-time value a `datetime-local` input expects. */
export function toDateTimeLocal(iso: string | null): string {
  const date = parse(iso);
  if (date === null) return '';
  const pad = (value: number): string => String(value).padStart(2, '0');
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}`
  );
}

/** A `datetime-local` value -> an ISO string, or `null` when the field is empty. */
export function fromDateTimeLocal(value: string): string | null {
  const date = parse(value);
  return date === null ? null : date.toISOString();
}
