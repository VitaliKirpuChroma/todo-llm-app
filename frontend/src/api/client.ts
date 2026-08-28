import type { Health, NewTask, ParsedTask, Task, TaskUpdate } from './types';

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

/** Reads FastAPI's `{"detail": ...}` error shape, with sensible fallbacks. */
async function readErrorMessage(response: Response): Promise<string> {
  try {
    const payload: unknown = await response.json();
    if (payload !== null && typeof payload === 'object' && 'detail' in payload) {
      const { detail } = payload as { detail: unknown };
      if (typeof detail === 'string') return detail;
      if (detail !== undefined) return JSON.stringify(detail);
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

/** The backend endpoints this app uses. */
export const tasksApi = {
  health: (): Promise<Health> => http.get<Health>('/health'),
  list: (): Promise<Task[]> => http.get<Task[]>('/tasks'),
  create: (task: NewTask): Promise<Task> => http.post<Task>('/tasks', task),
  update: (id: number, changes: TaskUpdate): Promise<Task> =>
    http.patch<Task>(`/tasks/${id}`, changes),
  remove: (id: number): Promise<void> => http.delete(`/tasks/${id}`),
  /** Natural language in, task fields out. Does not create anything. */
  parse: (text: string): Promise<ParsedTask> => http.post<ParsedTask>('/tasks/parse', { text }),
};
