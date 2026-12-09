// Pure helper: turns the answer of GET /ai/optimize (the running task, the
// most recent one, or {status: 'idle'}) into the state the Optimize page picks
// up with when it is opened again. Returns null when there is nothing to
// restore, and says whether polling has to be started for the job.

export function resumeState(data) {
  if (!data || !data.status || data.status === 'idle') return null;
  return {
    status: data.status,
    taskId: data.task_id,
    logs: data.logs || [],
    updated: data.updated || 0,
    poll: data.status === 'running',
  };
}