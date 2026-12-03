import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { z } from 'zod'
import { errorMessage } from '../api/client'
import { projectsApi } from '../api/endpoints'
import { longDate } from '../utils/format'
import { applyServerErrors } from '../utils/forms'
import { ConfirmDialog } from './Modal'
import { Avatar, Button, Field } from './ui'

const schema = z.object({
  email: z.string().trim().min(1, 'Enter an email').email('Enter a valid email address'),
})

function AddMember({ projectId, onAdded }) {
  const {
    register,
    handleSubmit,
    setError,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(schema), defaultValues: { email: '' } })

  const submit = async ({ email }) => {
    try {
      const { data } = await projectsApi.addMember(projectId, email)
      toast.success(`${data.user.name} added to the project`)
      reset()
      onAdded()
    } catch (error) {
      const status = error.response?.status
      if (status === 404 || status === 409) setError('email', { message: errorMessage(error) })
      else applyServerErrors(error, setError, ['email'])
    }
  }

  return (
    <form onSubmit={handleSubmit(submit)} noValidate className="flex flex-wrap items-start gap-2">
      <Field
        label="Add a member by email"
        type="email"
        placeholder="name@company.com"
        hint="They need a Taskboard account first."
        className="min-w-60 flex-1"
        error={errors.email?.message || errors.root?.message}
        {...register('email')}
      />
      <Button type="submit" loading={isSubmitting} className="mt-7">
        Add
      </Button>
    </form>
  )
}

export function MemberPanel({ project }) {
  const queryClient = useQueryClient()
  const [removing, setRemoving] = useState(null)
  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['project', project.id] })
    queryClient.invalidateQueries({ queryKey: ['activity', project.id] })
    queryClient.invalidateQueries({ queryKey: ['tasks'] })
  }

  const remove = useMutation({
    mutationFn: (userId) => projectsApi.removeMember(project.id, userId),
    onSuccess: () => {
      toast.success(`${removing.name} removed. Their open tasks are now unassigned.`)
      setRemoving(null)
      refresh()
    },
    onError: (error) => toast.error(errorMessage(error)),
  })

  const canManage = project.permissions.manage_members

  return (
    <div className="max-w-2xl">
      {canManage && (
        <div className="mb-6">
          <AddMember projectId={project.id} onAdded={refresh} />
        </div>
      )}
      <ul className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-surface shadow-xs">
        {project.members.map((m) => (
          <li key={m.user.id} className="flex items-center gap-3 px-4 py-3">
            <Avatar user={m.user} size="size-8" />
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium">
                {m.user.name}
                {m.is_owner && (
                  <span className="ml-2 rounded-md bg-accent-soft px-1.5 py-0.5 text-xs font-medium text-accent">
                    Owner
                  </span>
                )}
              </p>
              <p className="truncate text-sm text-muted">{m.user.email}</p>
            </div>
            <span className="hidden text-sm text-muted sm:inline">
              Joined {longDate(m.joined_at)}
            </span>
            {canManage && !m.is_owner && (
              <Button variant="ghost" onClick={() => setRemoving(m.user)}>
                Remove
              </Button>
            )}
          </li>
        ))}
      </ul>
      {!canManage && (
        <p className="mt-3 text-sm text-muted">Only the project owner can add or remove members.</p>
      )}
      <ConfirmDialog
        open={Boolean(removing)}
        title="Remove member?"
        text={`${removing?.name} will lose access to this project. Their open tasks will be unassigned.`}
        confirmLabel="Remove"
        loading={remove.isPending}
        onConfirm={() => remove.mutate(removing.id)}
        onClose={() => setRemoving(null)}
      />
    </div>
  )
}
