import type { Health, NewTask, ParseResult, Task, TaskUpdate } from './types';

const BASE_URL = '/api';

/** Thrown for any failed request; `status` is 0 when the server was unreachable. */
export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

/** Turns an unknown caught value into a message safe to show to the user. */
export function toErrorMessage(error: unknown): string {
  if (error instanceof ApiError || error instanceof Error) return error.message;
  return 'Something went wrong.';
}

type HttpMethod = 'GET' | 'POST' | 'PATCH' | 'DELETE';

/** Segments FastAPI puts at the head of `loc`; useless as a field label. */
const REQUEST_PARTS: ReadonlySet<string> = new Set(['body', 'query', 'path', 'header', 'cookie']);

/** Last meaningful segment of a validation error's `loc`, e.g. `title`. */
function fieldLabel(loc: unknown): string | null {
  if (!Array.isArray(loc)) return null;
  const last: unknown = loc[loc.length - 1];
  if (typeof last !== 'string' || REQUEST_PARTS.has(last)) return null;
  return last;
}

/**
 * One entry of a 422 `detail` array, as `field: message`. Only `loc` and `msg`
 * are read — `input` echoes what the user typed and never reaches the UI.
 */
function validationMessage(entry: unknown): string | null {
  if (entry === null || typeof entry !== 'object') return null;
  const { loc, msg } = entry as { loc?: unknown; msg?: unknown };
  if (typeof msg !== 'string' || msg === '') return null;
  const field = fieldLabel(loc);
  return field === null ? msg : `${field}: ${msg}`;
}

/** Reads FastAPI's `{"detail": ...}` error shape, with sensible fallbacks. */
async function readErrorMessage(response: Response): Promise<string> {
  try {
    const payload: unknown = await response.json();
    if (payload !== null && typeof payload === 'object' && 'detail' in payload) {
      const { detail } = payload as { detail: unknown };
      // A string for handler-raised errors; an array of entries for 422s.
      if (typeof detail === 'string' && detail !== '') return detail;
      if (Array.isArray(detail)) {
        const messages = detail.map(validationMessage).filter((msg) => msg !== null);
        if (messages.length > 0) return messages.join('; ');
      }
    }
  } catch {
    // Body was empty or not JSON — fall through to the generic message.
  }
  return `Request failed (${response.status}).`;
}

/** Sends a request and throws an ApiError unless the response is 2xx. */
async function send(path: string, method: HttpMethod, body?: unknown): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'Could not reach the server.');
  }

  if (!response.ok) throw new ApiError(response.status, await readErrorMessage(response));
  return response;
}

async function sendJson<T>(path: string, method: HttpMethod, body?: unknown): Promise<T> {
  const response = await send(path, method, body);
  return (await response.json()) as T;
}

/** Thin typed fetch wrapper. Callers use `tasksApi` below rather than this directly. */
export const http = {
  get: <T>(path: string): Promise<T> => sendJson<T>(path, 'GET'),
  post: <T>(path: string, body: unknown): Promise<T> => sendJson<T>(path, 'POST', body),
  patch: <T>(path: string, body: unknown): Promise<T> => sendJson<T>(path, 'PATCH', body),
  /** `DELETE` answers 204 No Content, so the body is never read. */
  delete: async (path: string): Promise<void> => {
    await send(path, 'DELETE');
  },
};

/**
 * The browser's IANA time zone, or `undefined` where it cannot be resolved.
 * `JSON.stringify` drops the key in that case, so the server falls back to its own clock.
 */
function localTimeZone(): string | undefined {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || undefined;
  } catch {
    return undefined;
  }
}

/** The backend endpoints this app uses. */
export const tasksApi = {
  health: (): Promise<Health> => http.get<Health>('/health'),
  list: (): Promise<Task[]> => http.get<Task[]>('/tasks'),
  create: (task: NewTask): Promise<Task> => http.post<Task>('/tasks', task),
  update: (id: number, changes: TaskUpdate): Promise<Task> =>
    http.patch<Task>(`/tasks/${id}`, changes),
  remove: (id: number): Promise<void> => http.delete(`/tasks/${id}`),
  /**
   * Natural language in, task fields out. Does not create anything.
   * The caller's time zone travels with the text so "tomorrow at 9" resolves
   * against the user's clock rather than the server's.
   */
  parse: (text: string): Promise<ParseResult> =>
    http.post<ParseResult>('/tasks/parse', { text, timezone: localTimeZone() }),
};
