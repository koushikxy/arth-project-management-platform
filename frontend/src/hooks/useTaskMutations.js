import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { errorDetails, errorMessage } from '../api/client'
import { tasksApi } from '../api/endpoints'

export function explain(error) {
  const details = errorDetails(error).filter((d) => typeof d === 'string')
  return details.length ? `${errorMessage(error)}: ${details.join('. ')}` : errorMessage(error)
}

export function useInvalidateTasks() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all(
      ['tasks', 'task', 'project', 'projects', 'dashboard', 'activity'].map((key) =>
        queryClient.invalidateQueries({ queryKey: [key] }),
      ),
    )
}

export function useUpdateTask() {
  const invalidate = useInvalidateTasks()
  return useMutation({
    mutationFn: ({ id, changes }) => tasksApi.update(id, changes),
    onSuccess: invalidate,
    onError: (error) => toast.error(explain(error)),
  })
}

export function useDeleteTask(onDone) {
  const invalidate = useInvalidateTasks()
  return useMutation({
    mutationFn: (id) => tasksApi.remove(id),
    onSuccess: async () => {
      toast.success('Task deleted')
      await invalidate()
      onDone?.()
    },
    onError: (error) => toast.error(explain(error)),
  })
}
