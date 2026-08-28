/** Types mirroring the backend API contract (base path `/api`). */

export type Priority = 'low' | 'medium' | 'high';

export const PRIORITIES: readonly Priority[] = ['low', 'medium', 'high'];

/** A task as returned by the backend. */
export interface Task {
  id: number;
  title: string;
  description: string;
  due_date: string | null;
  priority: Priority;
  completed: boolean;
  created_at: string;
  updated_at: string;
}

/** Body of `POST /api/tasks`. */
export interface NewTask {
  title: string;
  description?: string;
  due_date?: string | null;
  priority?: Priority;
}

/** Body of `PATCH /api/tasks/{id}` — every field is optional. */
export interface TaskUpdate {
  title?: string;
  description?: string;
  due_date?: string | null;
  priority?: Priority;
  completed?: boolean;
}

