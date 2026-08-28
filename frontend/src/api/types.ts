/** Types mirroring the backend API contract (base path `/api`). */

export type Priority = 'low' | 'medium' | 'high';

export const PRIORITIES: readonly Priority[] = ['low', 'medium', 'high'];

/** Length limits the backend enforces; mirrored on the inputs so typing stops first. */
export const MAX_TITLE_LENGTH = 200;
export const MAX_PARSE_TEXT_LENGTH = 500;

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

/** Result of `POST /api/tasks/parse` — a suggestion, not a stored task. */
export interface ParseResult {
  title: string;
  description: string;
  due_date: string | null;
  priority: Priority;
  /** `claude` = parsed by the LLM, `heuristic` = local fallback parser. */
  source: 'claude' | 'heuristic';
}

/** Result of `GET /api/health`. */
export interface Health {
  status: string;
  llm_configured: boolean;
}
