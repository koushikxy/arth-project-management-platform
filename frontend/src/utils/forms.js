import { errorDetails, errorMessage } from '../api/client'

export function applyServerErrors(error, setError, fields) {
  const details = errorDetails(error).filter(
    (d) => typeof d === 'object' && fields.includes(d.field),
  )
  details.forEach((d) => setError(d.field, { message: d.message }))
  if (details.length === 0) setError('root', { message: errorMessage(error) })
}
