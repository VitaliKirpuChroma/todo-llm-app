import type { Task, TaskUpdate } from '../api/types';
import { TaskItem } from './TaskItem';

interface TaskListProps {
  tasks: Task[];
  emptyMessage: string;
  onUpdate: (id: number, changes: TaskUpdate) => Promise<void>;
  onDelete: (id: number) => Promise<void>;
}

export function TaskList({ tasks, emptyMessage, onUpdate, onDelete }: TaskListProps): JSX.Element {
  if (tasks.length === 0) {
    return <p className="empty-state">{emptyMessage}</p>;
  }

  return (
    <ul className="task-list">
      {tasks.map((task) => (
        <TaskItem key={task.id} task={task} onUpdate={onUpdate} onDelete={onDelete} />
      ))}
    </ul>
  );
}
