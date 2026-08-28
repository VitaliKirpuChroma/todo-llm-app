import { useState } from 'react';
import type { FormEvent } from 'react';
import type { NewTask, Priority } from '../api/types';
import { MAX_TITLE_LENGTH, PRIORITIES } from '../api/types';
import { fromDateTimeLocal } from '../utils/dates';

interface TaskFormProps {
  onCreate: (task: NewTask) => Promise<void>;
}

/** Manual entry: title (required), optional due date and priority. */
export function TaskForm({ onCreate }: TaskFormProps): JSX.Element {
  const [title, setTitle] = useState('');
  const [dueDate, setDueDate] = useState('');
  const [priority, setPriority] = useState<Priority>('medium');
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (title.trim() === '' || saving) return;
    setSaving(true);
    try {
      await onCreate({ title: title.trim(), due_date: fromDateTimeLocal(dueDate), priority });
      setTitle('');
      setDueDate('');
      setPriority('medium');
    } catch {
      // Reported by the global error banner; the typed values stay put.
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="card task-form" onSubmit={(event) => void handleSubmit(event)}>
      <h2 className="card__title">Add a task</h2>

      <div className="field">
        <label htmlFor="task-title">Title</label>
        <input
          id="task-title"
          className="input"
          type="text"
          value={title}
          placeholder="What needs doing?"
          maxLength={MAX_TITLE_LENGTH}
          onChange={(event) => setTitle(event.target.value)}
        />
      </div>

      <div className="row">
        <div className="field">
          <label htmlFor="task-due">Due date</label>
          <input
            id="task-due"
            className="input"
            type="datetime-local"
            value={dueDate}
            onChange={(event) => setDueDate(event.target.value)}
          />
        </div>

        <div className="field field--narrow">
          <label htmlFor="task-priority">Priority</label>
          <select
            id="task-priority"
            className="input"
            value={priority}
            onChange={(event) => setPriority(event.target.value as Priority)}
          >
            {PRIORITIES.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="row row--end">
        <button
          type="submit"
          className="button button--primary"
          disabled={saving || title.trim() === ''}
        >
          {saving ? 'Adding…' : 'Add'}
        </button>
      </div>
    </form>
  );
}
