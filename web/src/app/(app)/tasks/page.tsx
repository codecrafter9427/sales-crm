"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import { Task, createTask, listTasks, updateTask } from "@/lib/api";

export default function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState("medium");
  const [description, setDescription] = useState("");
  const [statusFilter, setStatusFilter] = useState("open");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listTasks({
        status: statusFilter || undefined,
        page_size: 50,
      });
      setTasks(res.items);
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load tasks");
      setLoading(false);
    });
  }, [reload]);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await createTask({
        title,
        priority,
        description: description || undefined,
      });
      setTitle("");
      setDescription("");
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  }

  async function markDone(task: Task) {
    setError(null);
    try {
      await updateTask(task.id, { status: "completed" });
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  }

  return (
    <section className="panel wide">
      <p className="eyebrow">Follow-ups</p>
      <h1>Tasks</h1>
      <p className="muted">
        Create follow-up tasks and mark them complete. Overdue items also surface
        in the Next-best-action Inbox.
      </p>
      {error ? <p className="error" role="alert">{error}</p> : null}

      <form className="inline-form" onSubmit={onCreate}>
        <h2>New task</h2>
        <div className="form-grid">
          <label>
            Title
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
          </label>
          <label>
            Priority
            <select
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
            >
              <option value="low">low</option>
              <option value="medium">medium</option>
              <option value="high">high</option>
            </select>
          </label>
          <label>
            Description
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </label>
        </div>
        <button type="submit">Create task</button>
      </form>

      <div className="toolbar">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="open">Open</option>
          <option value="completed">Completed</option>
          <option value="">All</option>
        </select>
        <span className="muted">{tasks.length} tasks</span>
      </div>

      <div className="table-wrap">
        <StateMessage
          loading={loading}
          empty={!loading && tasks.length === 0}
          emptyText="No tasks for this filter."
        >
          <table>
            <thead>
              <tr>
                <th>Title</th>
                <th>Priority</th>
                <th>Status</th>
                <th>Due</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {tasks.map((task) => (
                <tr key={task.id}>
                  <td>{task.title}</td>
                  <td>
                    <span className="badge">{task.priority}</span>
                  </td>
                  <td>{task.status}</td>
                  <td>
                    {task.due_at
                      ? new Date(task.due_at).toLocaleString()
                      : "—"}
                  </td>
                  <td>
                    {task.status === "open" ? (
                      <button
                        type="button"
                        className="ghost"
                        onClick={() => markDone(task)}
                      >
                        Complete
                      </button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </StateMessage>
      </div>
    </section>
  );
}
