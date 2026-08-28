import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, tasksApi } from './client';
import type { ParseResult, Task } from './types';

const fetchMock = vi.fn<typeof fetch>();
vi.stubGlobal('fetch', fetchMock);

const task: Task = {
  id: 1,
  title: 'Buy milk',
  description: '',
  due_date: null,
  priority: 'medium',
  completed: false,
  created_at: '2026-08-28T10:00:00Z',
  updated_at: '2026-08-28T10:00:00Z',
};

const parsed: ParseResult = {
  title: 'Submit taxes',
  description: '',
  due_date: null,
  priority: 'medium',
  source: 'claude',
};

/** Minimal stand-in for a `Response`; only what the client actually reads. */
function respondWith(status: number, body: unknown): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response;
}

afterEach(() => {
  fetchMock.mockReset();
});

describe('api client', () => {
  it('returns parsed JSON on success', async () => {
    fetchMock.mockResolvedValue(respondWith(200, [task]));

    await expect(tasksApi.list()).resolves.toEqual([task]);
    expect(fetchMock).toHaveBeenCalledWith('/api/tasks', expect.objectContaining({ method: 'GET' }));
  });

  it('sends the JSON body on create', async () => {
    fetchMock.mockResolvedValue(respondWith(201, task));

    await tasksApi.create({ title: 'Buy milk' });

    expect(fetchMock).toHaveBeenCalledWith('/api/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: 'Buy milk' }),
    });
  });

  it('throws an ApiError carrying the status and the FastAPI detail', async () => {
    fetchMock.mockResolvedValue(respondWith(404, { detail: 'Task not found' }));

    const error = await tasksApi.update(9, { completed: true }).catch((cause: unknown) => cause);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404, message: 'Task not found' });
  });

  it('summarises a 422 detail array without echoing the submitted input', async () => {
    const longTitle = 'x'.repeat(300);
    fetchMock.mockResolvedValue(
      respondWith(422, {
        detail: [
          {
            type: 'string_too_long',
            loc: ['body', 'title'],
            msg: 'String should have at most 200 characters',
            input: longTitle,
          },
          {
            type: 'literal_error',
            loc: ['body', 'priority'],
            msg: "Input should be 'low', 'medium' or 'high'",
            input: 'urgent',
          },
        ],
      }),
    );

    const error = await tasksApi.create({ title: longTitle }).catch((cause: unknown) => cause);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 422,
      message:
        'title: String should have at most 200 characters; ' +
        "priority: Input should be 'low', 'medium' or 'high'",
    });
    expect((error as ApiError).message).not.toContain(longTitle);
  });

  it('falls back to a generic message when the detail is not readable', async () => {
    fetchMock.mockResolvedValue(respondWith(500, { detail: { unexpected: 'shape' } }));

    const error = await tasksApi.list().catch((cause: unknown) => cause);

    expect(error).toMatchObject({ status: 500, message: 'Request failed (500).' });
  });

  it('sends the browser time zone alongside the text when parsing', async () => {
    fetchMock.mockResolvedValue(respondWith(200, { ...parsed }));

    await tasksApi.parse('submit taxes next monday');

    const [, init] = fetchMock.mock.calls[0] ?? [];
    const body: unknown = JSON.parse(String(init?.body));
    expect(body).toEqual(
      expect.objectContaining({
        text: 'submit taxes next monday',
        timezone: expect.any(String) as unknown,
      }),
    );
  });

  it('resolves without reading a body on 204', async () => {
    const noContent = respondWith(204, undefined);
    const readBody = vi.spyOn(noContent, 'json');
    fetchMock.mockResolvedValue(noContent);

    await expect(tasksApi.remove(1)).resolves.toBeUndefined();
    expect(readBody).not.toHaveBeenCalled();
  });
});
