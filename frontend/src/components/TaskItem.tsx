import { useEffect, useRef, useState } from 'react';
import type { FormEvent, KeyboardEvent } from 'react';
import type { Priority, Task, TaskUpdate } from '../api/types';
import { MAX_TITLE_LENGTH, PRIORITIES } from '../api/types';
import { formatDueDate, fromDateTimeLocal, toDateTimeLocal } from '../utils/dates';
import { PriorityChip } from './PriorityChip';

interface TaskItemProps {
  task: Task;
  onUpdate: (id: number, changes: TaskUpdate) => Promise<void>;
  onDelete: (id: number) => Promise<void>;
}

/** One row of the list: complete/reopen, inline edit, delete. */
export function TaskItem({ task, onUpdate, onDelete }: TaskItemProps): JSX.Element {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(task.title);
  const [dueDate, setDueDate] = useState(toDateTimeLocal(task.due_date));
  const [priority, setPriority] = useState<Priority>(task.priority);
  const editButtonRef = useRef<HTMLButtonElement>(null);
  const returnFocus = useRef(false);

  // The Edit button only exists once the editor is gone, so focus moves back
  // after the re-render rather than inside `stopEditing`.
  useEffect(() => {
    if (editing || !returnFocus.current) return;
    returnFocus.current = false;
    editButtonRef.current?.focus();
  }, [editing]);

  function startEditing(): void {
    setTitle(task.title);
    setDueDate(toDateTimeLocal(task.due_date));
    setPriority(task.priority);
    setEditing(true);
  }

  function stopEditing(): void {
    returnFocus.current = true;
    setEditing(false);
  }

  async function save(): Promise<void> {
    if (title.trim() === '') return;
    try {
      await onUpdate(task.id, {
        title: title.trim(),
        due_date: fromDateTimeLocal(dueDate),
        priority,
      });
      stopEditing();
    } catch {
      // Reported by the global error banner; stay in edit mode so nothing is lost.
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    void save();
  }

  /** Escape abandons the edit, matching the Cancel button. */
  function handleKeyDown(event: KeyboardEvent<HTMLFormElement>): void {
    if (event.key !== 'Escape') return;
    event.preventDefault();
    stopEditing();
  }

  function runQuietly(action: Promise<void>): void {
    void action.catch(() => {
      // Reported by the global error banner.
    });
  }

  const dueLabel = formatDueDate(task.due_date);

  if (editing) {
    return (
      <li className="task task--editing">
        <form className="task__edit" onSubmit={handleSubmit} onKeyDown={handleKeyDown}>
          <div className="field">
            <label htmlFor={`edit-title-${task.id}`}>Title</label>
            <input
              id={`edit-title-${task.id}`}
              className="input"
              type="text"
              value={title}
              maxLength={MAX_TITLE_LENGTH}
              autoFocus
              onChange={(event) => setTitle(event.target.value)}
            />
          </div>

          <div className="row">
            <div className="field">
              <label htmlFor={`edit-due-${task.id}`}>Due date</label>
              <input
                id={`edit-due-${task.id}`}
                className="input"
                type="datetime-local"
                value={dueDate}
                onChange={(event) => setDueDate(event.target.value)}
              />
            </div>
            <div className="field field--narrow">
              <label htmlFor={`edit-priority-${task.id}`}>Priority</label>
              <select
                id={`edit-priority-${task.id}`}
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
            <button type="button" className="button" onClick={stopEditing}>
              Cancel
            </button>
            <button
              type="submit"
              className="button button--primary"
              disabled={title.trim() === ''}
            >
              Save
            </button>
          </div>
        </form>
      </li>
    );
  }

  return (
    <li className={`task${task.completed ? ' task--completed' : ''}`}>
      <input
        id={`task-${task.id}-completed`}
        type="checkbox"
        className="task__checkbox"
        checked={task.completed}
        aria-label={`Mark "${task.title}" as ${task.completed ? 'not done' : 'done'}`}
        onChange={(event) => runQuietly(onUpdate(task.id, { completed: event.target.checked }))}
      />

      <div className="task__body">
        <span className="task__title">{task.title}</span>
        <div className="task__meta">
          <PriorityChip priority={task.priority} />
          {dueLabel !== null && <span className="due">Due {dueLabel}</span>}
        </div>
        {task.description !== '' && <p className="task__description">{task.description}</p>}
      </div>

      <div className="task__actions">
        <button
          type="button"
          className="button button--small"
          ref={editButtonRef}
          onClick={startEditing}
        >
          Edit
        </button>
        <button
          type="button"
          className="button button--small button--danger"
          onClick={() => runQuietly(onDelete(task.id))}
        >
          Delete
        </button>
      </div>
    </li>
  );
}
