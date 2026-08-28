import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { Task } from '../api/types';
import { TaskItem } from './TaskItem';

const task: Task = {
  id: 7,
  title: 'Buy milk',
  description: '',
  due_date: '2026-09-01T09:30:00',
  priority: 'low',
  completed: false,
  created_at: '2026-08-28T10:00:00Z',
  updated_at: '2026-08-28T10:00:00Z',
};

function renderItem(overrides: Partial<Task> = {}) {
  const onUpdate = vi.fn().mockResolvedValue(undefined);
  const onDelete = vi.fn().mockResolvedValue(undefined);
  render(<TaskItem task={{ ...task, ...overrides }} onUpdate={onUpdate} onDelete={onDelete} />);
  return { onUpdate, onDelete };
}

describe('TaskItem', () => {
  it('renders the title, priority and due date', () => {
    renderItem();

    expect(screen.getByText('Buy milk')).toBeInTheDocument();
    expect(screen.getByText('low')).toBeInTheDocument();
    expect(screen.getByText(/^Due /)).toBeInTheDocument();
  });

  it('reports completion when the checkbox is ticked', async () => {
    const user = userEvent.setup();
    const { onUpdate } = renderItem();

    await user.click(screen.getByRole('checkbox'));

    expect(onUpdate).toHaveBeenCalledWith(task.id, { completed: true });
  });

  it('opens an inline editor and saves the edited title', async () => {
    const user = userEvent.setup();
    const { onUpdate } = renderItem();

    await user.click(screen.getByRole('button', { name: 'Edit' }));
    const titleInput = screen.getByLabelText('Title');
    await user.clear(titleInput);
    await user.type(titleInput, 'Buy oat milk');
    await user.click(screen.getByRole('button', { name: 'Save' }));

    expect(onUpdate).toHaveBeenCalledWith(
      task.id,
      expect.objectContaining({ title: 'Buy oat milk', priority: 'low' }),
    );
  });

  it('saves when Enter is pressed in the title field', async () => {
    const user = userEvent.setup();
    const { onUpdate } = renderItem();

    await user.click(screen.getByRole('button', { name: 'Edit' }));
    const titleInput = screen.getByLabelText('Title');
    await user.clear(titleInput);
    await user.type(titleInput, 'Buy oat milk{Enter}');

    expect(onUpdate).toHaveBeenCalledWith(
      task.id,
      expect.objectContaining({ title: 'Buy oat milk' }),
    );
  });

  it('discards the edit when Escape is pressed', async () => {
    const user = userEvent.setup();
    const { onUpdate } = renderItem();

    await user.click(screen.getByRole('button', { name: 'Edit' }));
    await user.type(screen.getByLabelText('Title'), ' and bread');
    await user.keyboard('{Escape}');

    expect(onUpdate).not.toHaveBeenCalled();
    expect(screen.queryByLabelText('Title')).not.toBeInTheDocument();
    expect(screen.getByText('Buy milk')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Edit' })).toHaveFocus();
  });
});
