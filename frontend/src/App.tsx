import { useMemo, useState } from 'react';
import { FilterBar, filterTasks } from './components/FilterBar';
import type { Filter } from './components/FilterBar';
import { SmartInput } from './components/SmartInput';
import { TaskForm } from './components/TaskForm';
import { TaskList } from './components/TaskList';
import { useHealth } from './hooks/useHealth';
import { useTasks } from './hooks/useTasks';

const EMPTY_MESSAGES: Record<Filter, string> = {
  all: 'No tasks yet — add one above.',
  active: 'Nothing left to do. Nice.',
  done: 'No completed tasks yet.',
};

export default function App(): JSX.Element {
  const { tasks, loading, error, dismissError, addTask, updateTask, removeTask } = useTasks();
  const [filter, setFilter] = useState<Filter>('all');
  const health = useHealth();

  const visible = useMemo(() => filterTasks(tasks, filter), [tasks, filter]);
  const counts = useMemo<Record<Filter, number>>(() => {
    const done = tasks.filter((task) => task.completed).length;
    return { all: tasks.length, active: tasks.length - done, done };
  }, [tasks]);

  return (
    <main className="page">
      <header className="page__header">
        <h1>Tasks</h1>
        {health !== null && (
          <span className={`badge badge--${health.llm_configured ? 'claude' : 'heuristic'}`}>
            {health.llm_configured ? 'AI parsing on' : 'offline parsing'}
          </span>
        )}
      </header>

      {error !== null && (
        <div className="banner" role="alert">
          <span>{error}</span>
          <button type="button" className="banner__close" aria-label="Dismiss error" onClick={dismissError}>
            ×
          </button>
        </div>
      )}

      <SmartInput onCreate={addTask} />
      <TaskForm onCreate={addTask} />

      <section className="card" aria-label="Task list">
        <FilterBar value={filter} counts={counts} onChange={setFilter} />
        {loading ? (
          <p className="empty-state">Loading tasks…</p>
        ) : (
          <TaskList
            tasks={visible}
            emptyMessage={EMPTY_MESSAGES[filter]}
            onUpdate={updateTask}
            onDelete={removeTask}
          />
        )}
      </section>
    </main>
  );
}
