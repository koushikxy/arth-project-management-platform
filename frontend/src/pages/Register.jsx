import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router'
import { z } from 'zod'
import { authApi } from '../api/endpoints'
import { Button, Field } from '../components/ui'
import AuthLayout from '../layouts/AuthLayout'
import { applyServerErrors } from '../utils/forms'
import { usePageTitle } from '../hooks/usePageTitle'

const schema = z
  .object({
    name: z.string().trim().min(1, 'Enter your name').max(100, 'Keep it under 100 characters'),
    email: z.string().trim().min(1, 'Enter your email').email('Enter a valid email address'),
    password: z
      .string()
      .min(12, 'Use at least 12 characters')
      .max(128, 'Keep it under 128 characters'),
    confirm: z.string().min(1, 'Type your password again'),
  })
  .refine((v) => v.password === v.confirm, {
    path: ['confirm'],
    message: 'Passwords don’t match',
  })

export default function Register() {
  usePageTitle('Create account')
  const navigate = useNavigate()
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(schema) })

  const onSubmit = async ({ name, email, password }) => {
    try {
      await authApi.register({ name, email, password })
      navigate('/login', { state: { registered: true, email } })
    } catch (error) {
      if (error.response?.status === 409) {
        setError('email', { message: 'An account with this email already exists' })
        return
      }
      applyServerErrors(error, setError, ['name', 'email', 'password'])
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Then create a project and add your team."
      footer={
        <>
          Already have an account?{' '}
          <Link to="/login" className="inline-block py-1 font-medium text-accent hover:underline">
            Log in
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
        <Field
          label="Name"
          autoComplete="name"
          error={errors.name?.message}
          {...register('name')}
        />
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register('email')}
        />
        <Field
          label="Password"
          type="password"
          autoComplete="new-password"
          hint="At least 12 characters. A short sentence works well."
          error={errors.password?.message}
          {...register('password')}
        />
        <Field
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          error={errors.confirm?.message}
          {...register('confirm')}
        />
        {errors.root && (
          <p role="alert" className="text-sm text-danger">
            {errors.root.message}
          </p>
        )}
        <Button type="submit" loading={isSubmitting} className="w-full">
          Create account
        </Button>
      </form>
    </AuthLayout>
  )
}
