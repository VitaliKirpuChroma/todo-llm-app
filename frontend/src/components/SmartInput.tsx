import { useState } from 'react';
import { tasksApi, toErrorMessage } from '../api/client';
import type { NewTask, ParseResult } from '../api/types';
import { MAX_PARSE_TEXT_LENGTH } from '../api/types';
import { formatDueDate } from '../utils/dates';
import { PriorityChip } from './PriorityChip';

interface SmartInputProps {
  onCreate: (task: NewTask) => Promise<void>;
}

type Status = 'idle' | 'parsing' | 'creating';

const EXAMPLE = 'e.g. remind me to submit taxes next Monday at noon';

/**
 * The LLM feature: free text -> `POST /api/tasks/parse` -> a preview the user
 * confirms before anything is created.
 *
 * Only parse failures are shown here: they belong to this card and reach no
 * other UI. Failures of `onCreate` are a mutation, and those are reported once
 * by the app-level error banner.
 */
export function SmartInput({ onCreate }: SmartInputProps): JSX.Element {
  const [text, setText] = useState('');
  const [preview, setPreview] = useState<ParseResult | null>(null);
  const [status, setStatus] = useState<Status>('idle');
  const [parseError, setParseError] = useState<string | null>(null);

  async function handleParse(): Promise<void> {
    if (text.trim() === '') return;
    setStatus('parsing');
    setParseError(null);
    try {
      setPreview(await tasksApi.parse(text.trim()));
    } catch (cause) {
      // The typed text is left untouched so the user can retry or edit it.
      setParseError(toErrorMessage(cause));
    } finally {
      setStatus('idle');
    }
  }

  async function handleAdd(): Promise<void> {
    if (preview === null) return;
    setStatus('creating');
    setParseError(null);
    try {
      await onCreate({
        title: preview.title,
        description: preview.description,
        due_date: preview.due_date,
        priority: preview.priority,
      });
      setPreview(null);
      setText('');
    } catch {
      // Already shown in the global banner; keep the preview so a retry costs
      // nothing, and do not repeat the same message here.
    } finally {
      setStatus('idle');
    }
  }

  function handleCancel(): void {
    setPreview(null);
    setParseError(null);
  }

  const busy = status !== 'idle';
  const dueDate = preview === null ? null : formatDueDate(preview.due_date);

  return (
    <section className="card smart-input" aria-labelledby="smart-input-heading">
      <h2 id="smart-input-heading" className="card__title">
        <span aria-hidden="true">✨</span> Smart add
      </h2>

      <div className="row">
        <label className="visually-hidden" htmlFor="smart-input-text">
          Describe a task in plain language
        </label>
        <input
          id="smart-input-text"
          className="input"
          type="text"
          value={text}
          placeholder={EXAMPLE}
          maxLength={MAX_PARSE_TEXT_LENGTH}
          disabled={busy}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter') void handleParse();
          }}
        />
        <button
          type="button"
          className="button button--primary"
          disabled={busy || text.trim() === ''}
          onClick={() => void handleParse()}
        >
          {status === 'parsing' ? 'Parsing…' : 'Parse'}
        </button>
      </div>

      {/* Kept mounted so screen readers announce the change, not the insertion. */}
      <p className="visually-hidden" role="status">
        {status === 'parsing' ? 'Parsing your text…' : ''}
      </p>

      {parseError !== null && (
        <p className="inline-error" role="alert">
          {parseError}
        </p>
      )}

      {preview !== null && (
        <div
          className="preview"
          role="region"
          aria-live="polite"
          aria-label="Parsed task preview"
          aria-busy={status === 'creating'}
        >
          <div className="preview__header">
            <span className="preview__title">{preview.title}</span>
            <span className={`badge badge--${preview.source}`}>
              {preview.source === 'claude' ? 'AI' : 'offline'}
            </span>
          </div>
          <div className="preview__meta">
            <PriorityChip priority={preview.priority} />
            <span className="due">{dueDate ?? 'No due date'}</span>
          </div>
          {preview.description !== '' && <p className="preview__description">{preview.description}</p>}
          <div className="row row--end">
            <button type="button" className="button" onClick={handleCancel} disabled={busy}>
              Cancel
            </button>
            <button
              type="button"
              className="button button--primary"
              onClick={() => void handleAdd()}
              disabled={busy}
            >
              {status === 'creating' ? 'Adding…' : 'Add task'}
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
