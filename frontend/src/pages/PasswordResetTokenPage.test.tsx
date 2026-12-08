import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { renderWithProviders } from '@/test/render'

import { PasswordResetTokenPage } from './PasswordResetTokenPage'

function passwordResetTokenRoutes() {
  return (
    <Routes>
      <Route
        path="/users/password/reset/:userIdentifier/:token"
        element={<PasswordResetTokenPage />}
      />
      <Route
        path="/users/password/reset/confirm"
        element={<h1>Форма нового пароля</h1>}
      />
      <Route
        path="/users/password/reset"
        element={<h1>Запрос новой ссылки</h1>}
      />
    </Routes>
  )
}

describe('PasswordResetTokenPage', () => {
  it.each([503, 'network', 'malformed'] as const)('offers retry after a temporary validation failure (%s)', async (failure) => {
    const user = userEvent.setup()
    let attempts = 0
    const fetchMock = vi.fn(async () => {
      attempts++
      if (attempts === 1) {
        if (failure === 'network') throw new TypeError('Failed to fetch')
        return Response.json(failure === 'malformed' ? {} : { detail: 'Временный сбой.' }, { status: failure === 'malformed' ? 200 : 503 })
      }
      return Response.json({ valid: true })
    })
    vi.stubGlobal('fetch', fetchMock)
    renderWithProviders(passwordResetTokenRoutes(), { initialRoute: '/users/password/reset/encoded-user/safe-token' })
    const retry = await screen.findByRole('button', { name: 'Повторить' })
    expect(screen.getByRole('heading', { name: 'Не удалось проверить ссылку' })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Ссылка не работает' })).not.toBeInTheDocument()
    retry.focus()
    await user.keyboard('{Enter}')
    expect(await screen.findByRole('heading', { name: 'Форма нового пароля' })).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })
  it('exchanges the URL token and replaces it with the clean form route', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(
      JSON.stringify({ valid: true }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    ))
    vi.stubGlobal('fetch', fetchMock)
    renderWithProviders(passwordResetTokenRoutes(), {
      initialRoute: '/users/password/reset/encoded-user/safe-token',
    })

    expect(await screen.findByRole('heading', {
      name: 'Форма нового пароля',
    })).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/auth/password/reset/token/',
      expect.objectContaining({
        method: 'POST',
        credentials: 'same-origin',
        body: JSON.stringify({
          userIdentifier: 'encoded-user',
          token: 'safe-token',
        }),
      }),
    )
    expect(screen.queryByText('safe-token')).not.toBeInTheDocument()
  })

  it('shows a generic error and recovery links for an invalid token', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(
      JSON.stringify({
        errors: {
          token: [
            'Ссылка для восстановления недействительна или устарела.',
          ],
        },
      }),
      { status: 400, headers: { 'Content-Type': 'application/json' } },
    )))
    renderWithProviders(passwordResetTokenRoutes(), {
      initialRoute: '/users/password/reset/encoded-user/expired-token',
    })

    expect(await screen.findByRole('heading', {
      name: 'Ссылка не работает',
    })).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Ссылка для восстановления недействительна или устарела.',
    )
    expect(screen.getByRole('link', { name: 'Запросить новую ссылку' }))
      .toHaveAttribute('href', '/users/password/reset')
    expect(screen.queryByRole('link', { name: 'Прежняя версия восстановления' })).not.toBeInTheDocument()
  })
})
