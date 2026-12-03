import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { applyServerErrors } from '../utils/forms'
import { Button, Field } from './ui'

const schema = z.object({
  name: z
    .string()
    .trim()
    .min(3, 'Use at least 3 characters')
    .max(100, 'Keep it under 100 characters'),
  description: z.string().trim().max(2000, 'Keep it under 2000 characters'),
})

export function ProjectForm({ project, submitLabel, onSubmit, onCancel }) {
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(schema),
    defaultValues: { name: project?.name ?? '', description: project?.description ?? '' },
  })

  const submit = async (values) => {
    try {
      await onSubmit(values)
    } catch (error) {
      applyServerErrors(error, setError, ['name', 'description'])
    }
  }

  return (
    <form onSubmit={handleSubmit(submit)} noValidate className="space-y-4">
      <Field label="Name" autoFocus error={errors.name?.message} {...register('name')} />
      <Field
        label="Description"
        as="textarea"
        rows={4}
        hint="Optional. What is this project for?"
        error={errors.description?.message}
        {...register('description')}
      />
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
