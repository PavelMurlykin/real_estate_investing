import { Notice } from '@/shared/ui/Notice'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '@/api/client'

import {
  sessionQueryOptions,
  validatePasswordResetToken,
} from '@/api/queries'
import {
  accountFormErrors,
  type AccountFormErrors,
} from '@/features/account/formErrors'
import { useDocumentTitle } from '@/shared/lib/useDocumentTitle'
import { ErrorState, PageLoadingState } from '@/shared/ui/AsyncState'

export function PasswordResetTokenPage() {
  useDocumentTitle('Проверка ссылки')
  const navigate = useNavigate()
  const { userIdentifier, token } = useParams()
  const sessionQuery = useQuery(sessionQueryOptions)
  const validationStarted = useRef(false)
  const [errors, setErrors] = useState<AccountFormErrors>({})
  const tokenMutation = useMutation({
    mutationFn: validatePasswordResetToken,
    onSuccess: () => {
      navigate('/users/password/reset/confirm', { replace: true })
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 400) {
        setErrors(accountFormErrors(
          error,
          'Ссылка для восстановления недействительна или устарела.',
        ))
      }
    },
  })

  useEffect(() => {
    if (
      !sessionQuery.isSuccess
      || !userIdentifier
      || !token
      || validationStarted.current
    ) {
      return
    }
    validationStarted.current = true
    tokenMutation.mutate({ userIdentifier, token })
  }, [
    sessionQuery.isSuccess,
    token,
    tokenMutation,
    userIdentifier,
  ])

  if (sessionQuery.isError) {
    return <ErrorState isRetrying={sessionQuery.isFetching} onRetry={() => sessionQuery.refetch()} />
  }
  if (tokenMutation.isError && !(tokenMutation.error instanceof ApiError && tokenMutation.error.status === 400)) {
    return <ErrorState title="Не удалось проверить ссылку" onRetry={async () => {
      if (userIdentifier && token) await tokenMutation.mutateAsync({ userIdentifier, token })
    }} />
  }
  if (errors.token || errors.form) {
    return (
      <div className="auth-page">
        <section className="auth-card" aria-labelledby="reset-link-error-title">
          <header className="auth-card__header">
            <span className="eyebrow">Доступ к аккаунту</span>
            <h1 id="reset-link-error-title">Ссылка не работает</h1>
            <Notice as="p" tone="error" role="alert" >
              {errors.token ?? errors.form}
            </Notice>
          </header>
          <div className="auth-card__links">
            <Link to="/users/password/reset">Запросить новую ссылку</Link>
          </div>
        </section>
      </div>
    )
  }
  return <PageLoadingState />
}
