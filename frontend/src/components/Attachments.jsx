import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'
import { toast } from 'sonner'
import { errorMessage } from '../api/client'
import { attachmentsApi } from '../api/endpoints'
import { explain } from '../hooks/useTaskMutations'
import { dateTime } from '../utils/format'
import { ConfirmDialog } from './Modal'
import { Button, ErrorState, Skeleton } from './ui'

const ACCEPT = '.png,.jpg,.jpeg,.gif,.webp,.pdf,.txt,.csv,.md,.docx,.xlsx,.pptx,.zip'
const MAX_MB = 5

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

async function download(file) {
  try {
    const blob = await attachmentsApi.download(file.id)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = file.filename
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch (error) {
    toast.error(errorMessage(error))
  }
}

export function Attachments({ task }) {
  const queryClient = useQueryClient()
  const input = useRef(null)
  const [removing, setRemoving] = useState(null)
  const queryKey = ['attachments', task.id]
  const query = useQuery({ queryKey, queryFn: () => attachmentsApi.list(task.id) })
  const refresh = () => {
    queryClient.invalidateQueries({ queryKey })
    queryClient.invalidateQueries({ queryKey: ['activity'] })
  }

  const upload = useMutation({
    mutationFn: (file) => attachmentsApi.upload(task.id, file),
    onSuccess: ({ data }) => {
      toast.success(`${data.filename} attached`)
      refresh()
    },
    onError: (error) => toast.error(explain(error)),
  })

  const remove = useMutation({
    mutationFn: (id) => attachmentsApi.remove(id),
    onSuccess: () => {
      toast.success('File deleted')
      setRemoving(null)
      refresh()
    },
    onError: (error) => toast.error(errorMessage(error)),
  })

  const onPick = (event) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    if (file.size > MAX_MB * 1024 * 1024) {
      toast.error(`Files can be at most ${MAX_MB} MB`)
      return
    }
    upload.mutate(file)
  }

  const files = query.data?.data ?? []

  return (
    <section className="mt-8">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="text-[13px] font-semibold text-muted">
          Attachments
          {files.length > 0 && (
            <span className="ml-2 font-mono text-sm font-normal text-muted">{files.length}</span>
          )}
        </h2>
        <input
          ref={input}
          type="file"
          accept={ACCEPT}
          onChange={onPick}
          className="sr-only"
          aria-label="Choose a file to attach"
          tabIndex={-1}
        />
        <Button
          variant="secondary"
          loading={upload.isPending}
          onClick={() => input.current.click()}
        >
          Attach file
        </Button>
      </div>

      {query.isPending && <Skeleton className="h-16" />}
      {query.isError && (
        <ErrorState message={errorMessage(query.error)} onRetry={() => query.refetch()} />
      )}
      {query.isSuccess && files.length === 0 && (
        <p className="text-sm text-muted">
          No files yet. Images, PDFs, office documents, text and zip files up to {MAX_MB} MB.
        </p>
      )}
      {files.length > 0 && (
        <ul className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-surface shadow-xs">
          {files.map((file) => (
            <li key={file.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2.5">
              <button
                type="button"
                onClick={() => download(file)}
                className="min-w-0 flex-1 basis-48 py-1 text-left text-sm font-medium [overflow-wrap:anywhere] hover:underline"
              >
                {file.filename}
              </button>
              <span className="font-mono text-xs text-muted">{formatSize(file.size)}</span>
              <span className="text-xs text-muted">
                {file.uploaded_by?.name ?? 'Former member'} · {dateTime(file.created_at)}
              </span>
              {file.can_delete && (
                <Button variant="ghost" onClick={() => setRemoving(file)}>
                  Delete
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}

      <ConfirmDialog
        open={Boolean(removing)}
        title="Delete this file?"
        text={`${removing?.filename} will be removed from the task for everyone.`}
        confirmLabel="Delete file"
        loading={remove.isPending}
        onConfirm={() => remove.mutate(removing.id)}
        onClose={() => setRemoving(null)}
      />
    </section>
  )
}
