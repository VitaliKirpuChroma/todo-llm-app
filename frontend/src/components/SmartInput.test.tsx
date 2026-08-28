import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { tasksApi } from '../api/client';
import type { ParseResult } from '../api/types';
import { SmartInput } from './SmartInput';

// Only the network call is replaced; ApiError and the error helper stay real.
vi.mock('../api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api/client')>();
  return { ...actual, tasksApi: { ...actual.tasksApi, parse: vi.fn() } };
});

const parsed: ParseResult = {
  title: 'Submit taxes',
  description: 'Annual tax return',
  due_date: '2026-09-07T12:00:00',
  priority: 'high',
  source: 'claude',
};

beforeEach(() => {
  vi.mocked(tasksApi.parse).mockReset();
});

describe('SmartInput', () => {
  it('parses text into a preview and creates the task on confirm', async () => {
    const user = userEvent.setup();
    vi.mocked(tasksApi.parse).mockResolvedValue(parsed);
    const onCreate = vi.fn().mockResolvedValue(undefined);

    render(<SmartInput onCreate={onCreate} />);

    await user.type(
      screen.getByLabelText(/describe a task in plain language/i),
      'submit taxes next monday at noon',
    );
    await user.click(screen.getByRole('button', { name: 'Parse' }));

    expect(tasksApi.parse).toHaveBeenCalledWith('submit taxes next monday at noon');
    expect(await screen.findByText('Submit taxes')).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Parsed task preview' })).toBeInTheDocument();
    expect(screen.getByText('AI')).toBeInTheDocument();
    expect(screen.getByText('high')).toBeInTheDocument();
    expect(onCreate).not.toHaveBeenCalled();

    await user.click(screen.getByRole('button', { name: 'Add task' }));

    expect(onCreate).toHaveBeenCalledWith({
      title: 'Submit taxes',
      description: 'Annual tax return',
      due_date: '2026-09-07T12:00:00',
      priority: 'high',
    });
  });

  it('shows an inline error and keeps the typed text when parsing fails', async () => {
    const user = userEvent.setup();
    vi.mocked(tasksApi.parse).mockRejectedValue(new Error('Parser unavailable'));
    const onCreate = vi.fn().mockResolvedValue(undefined);

    render(<SmartInput onCreate={onCreate} />);

    const input = screen.getByLabelText(/describe a task in plain language/i);
    await user.type(input, 'water the plants');
    await user.click(screen.getByRole('button', { name: 'Parse' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Parser unavailable');
    expect(input).toHaveValue('water the plants');
    expect(screen.queryByRole('button', { name: 'Add task' })).not.toBeInTheDocument();
  });

  it('keeps the preview and leaves a failed create to the global banner', async () => {
    const user = userEvent.setup();
    vi.mocked(tasksApi.parse).mockResolvedValue(parsed);
    const onCreate = vi.fn().mockRejectedValue(new Error('Could not reach the server.'));

    render(<SmartInput onCreate={onCreate} />);

    await user.type(screen.getByLabelText(/describe a task in plain language/i), 'submit taxes');
    await user.click(screen.getByRole('button', { name: 'Parse' }));
    await user.click(await screen.findByRole('button', { name: 'Add task' }));

    expect(onCreate).toHaveBeenCalled();
    // The banner owns mutation failures; the card must not repeat the message.
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Add task' })).toBeInTheDocument();
    expect(screen.getByText('Submit taxes')).toBeInTheDocument();
  });
});
