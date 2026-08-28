import type { Priority } from '../api/types';

interface PriorityChipProps {
  priority: Priority;
}

/** Small colour-coded label: high = red, medium = amber, low = blue-grey. */
export function PriorityChip({ priority }: PriorityChipProps): JSX.Element {
  return (
    <span className={`chip chip--${priority}`} title={`${priority} priority`}>
      {priority}
    </span>
  );
}
