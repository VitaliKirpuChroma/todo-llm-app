import type { Task } from '../api/types';

export type Filter = 'all' | 'active' | 'done';

const FILTERS: readonly { value: Filter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'active', label: 'Active' },
  { value: 'done', label: 'Done' },
];

/** Client-side filtering of the already loaded list. */
export function filterTasks(tasks: Task[], filter: Filter): Task[] {
  switch (filter) {
    case 'active':
      return tasks.filter((task) => !task.completed);
    case 'done':
      return tasks.filter((task) => task.completed);
    case 'all':
      return tasks;
  }
}

interface FilterBarProps {
  value: Filter;
  counts: Record<Filter, number>;
  onChange: (filter: Filter) => void;
}

export function FilterBar({ value, counts, onChange }: FilterBarProps): JSX.Element {
  return (
    <div className="filter-bar" role="group" aria-label="Filter tasks">
      {FILTERS.map((filter) => (
        <button
          key={filter.value}
          type="button"
          className={`button button--small${filter.value === value ? ' button--active' : ''}`}
          aria-pressed={filter.value === value}
          onClick={() => onChange(filter.value)}
        >
          {filter.label} ({counts[filter.value]})
        </button>
      ))}
    </div>
  );
}
