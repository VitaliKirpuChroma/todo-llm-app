import { useCallback, useEffect, useState } from 'react';
import { tasksApi, toErrorMessage } from '../api/client';
import type { NewTask, Task, TaskUpdate } from '../api/types';

export interface UseTasks {
  tasks: Task[];
  loading: boolean;
  /** Message of the most recent failure, or `null`. Rendered as a dismissible banner. */
  error: string | null;
  dismissError: () => void;
  addTask: (task: NewTask) => Promise<void>;
  updateTask: (id: number, changes: TaskUpdate) => Promise<void>;
  removeTask: (id: number) => Promise<void>;
}

/**
 * Owns the task list: loads it once on mount and keeps it in sync by folding
 * each mutation's response into local state (no refetch needed).
 *
 * Mutations record the failure in `error` — the single place a failed mutation
 * is shown — *and* re-throw, so a caller that has local UI to preserve (e.g. the
 * smart-add preview) can react without repeating the message.
 */
export function useTasks(): UseTasks {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async <T,>(action: () => Promise<T>): Promise<T> => {
    try {
      const result = await action();
      setError(null);
      return result;
    } catch (cause) {
      setError(toErrorMessage(cause));
      throw cause;
    }
  }, []);

  const load = useCallback(async (): Promise<void> => {
    setLoading(true);
    try {
      setTasks(await run(tasksApi.list));
    } catch {
      // Already surfaced through `error`; keep whatever list we had.
    } finally {
      setLoading(false);
    }
  }, [run]);

  useEffect(() => {
    void load();
  }, [load]);

  const addTask = useCallback(
    async (task: NewTask): Promise<void> => {
      const created = await run(() => tasksApi.create(task));
      setTasks((current) => [created, ...current]);
    },
    [run],
  );

  const updateTask = useCallback(
    async (id: number, changes: TaskUpdate): Promise<void> => {
      const updated = await run(() => tasksApi.update(id, changes));
      setTasks((current) => current.map((task) => (task.id === id ? updated : task)));
    },
    [run],
  );

  const removeTask = useCallback(
    async (id: number): Promise<void> => {
      await run(() => tasksApi.remove(id));
      setTasks((current) => current.filter((task) => task.id !== id));
    },
    [run],
  );

  const dismissError = useCallback(() => setError(null), []);

  return { tasks, loading, error, dismissError, addTask, updateTask, removeTask };
}
