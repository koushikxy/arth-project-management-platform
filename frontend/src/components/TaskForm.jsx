import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { PRIORITIES, STATUSES, todayIso } from '../utils/format'
import { applyServerErrors } from '../utils/forms'
import { Button, Field } from './ui'

const FIELDS = ['title', 'description', 'priority', 'status', 'due_date', 'assignee_id']

function makeSchema(originalDue) {
  return z.object({
    title: z.string().trim().min(3, 'Use at least 3 characters').max(200, 'Keep it under 200'),
    description: z.string().trim().max(5000, 'Keep it under 5000 characters'),
    priority: z.enum(['low', 'medium', 'high']),
    status: z.enum(['todo', 'in_progress', 'completed']),
    due_date: z
      .string()
      .refine((v) => !v || v === originalDue || v >= todayIso(), 'Pick today or a later date'),
    assignee_id: z.string(),
  })
}

function toPayload(values, isEdit) {
  const payload = {
    title: values.title.trim(),
    description: values.description.trim() || null,
    priority: values.priority,
    due_date: values.due_date || null,
    assignee_id: values.assignee_id ? Number(values.assignee_id) : null,
  }
  if (isEdit) payload.status = values.status
  return payload
}

export function TaskForm({ task, members, submitLabel, onSubmit, onCancel }) {
  const isEdit = Boolean(task)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(makeSchema(task?.due_date ?? '')),
    defaultValues: {
      title: task?.title ?? '',
      description: task?.description ?? '',
      priority: task?.priority ?? 'medium',
      status: task?.status ?? 'todo',
      due_date: task?.due_date ?? '',
      assignee_id: task?.assignee ? String(task.assignee.id) : '',
    },
  })

  const submit = async (values) => {
    try {
      await onSubmit(toPayload(values, isEdit))
    } catch (error) {
      applyServerErrors(error, setError, FIELDS)
    }
  }

  return (
    <form onSubmit={handleSubmit(submit)} noValidate className="space-y-4">
      <Field label="Title" autoFocus error={errors.title?.message} {...register('title')} />
      <Field
        label="Description"
        as="textarea"
        rows={4}
        hint="Needed before the task can be marked as completed."
        error={errors.description?.message}
        {...register('description')}
      />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field
          label="Priority"
          as="select"
          error={errors.priority?.message}
          {...register('priority')}
        >
          {PRIORITIES.map((p) => (
            <option key={p.value} value={p.value}>
              {p.label}
            </option>
          ))}
        </Field>
        <Field
          label="Due date"
          type="date"
          error={errors.due_date?.message}
          {...register('due_date')}
        />
        <Field
          label="Assignee"
          as="select"
          error={errors.assignee_id?.message}
          {...register('assignee_id')}
        >
          <option value="">Unassigned</option>
          {members.map((m) => (
            <option key={m.user.id} value={m.user.id}>
              {m.user.name}
            </option>
          ))}
        </Field>
        {isEdit && (
          <Field label="Status" as="select" error={errors.status?.message} {...register('status')}>
            {STATUSES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </Field>
        )}
      </div>
      {errors.root && (
        <p role="alert" className="text-sm text-danger">
          {errors.root.message}
        </p>
      )}
      <div className="flex justify-end gap-2 pt-2">
        <Button variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" loading={isSubmitting}>
          {submitLabel}
        </Button>
      </div>
    </form>
  )
}
