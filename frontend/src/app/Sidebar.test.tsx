import { screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import type { Session } from '@/api/schemas'
import { createTestQueryClient, renderWithProviders } from '@/test/render'

import { Sidebar } from './Sidebar'

const authenticatedSession: Session = {
  isAuthenticated: true,
  user: {
    id: 1,
    displayName: 'Анна Иванова',
    email: 'anna@example.com',
    agencyName: 'Север',
  },
  capabilities: {
    manageCatalogs: false,
    syncExternalData: false,
    viewPrivateRecords: true,
    viewAllPrivateRecords: false,
  },
}

describe('Sidebar', () => {
  it.each([
    ['/', 'Главная'],
    ['/property/7/update', 'Объекты недвижимости'],
    ['/property/company-groups/7/update', 'Группы компаний'],
    ['/property/developers/7/update', 'Застройщики'],
    ['/property/complexes/7', 'Жилые комплексы'],
    ['/bank/mortgage-programs/7/edit', 'Ипотечные программы'],
    ['/bank/developer-programs/7/edit', 'Программы застройщиков'],
    ['/bank/key-rate', 'Ключевая ставка'],
    ['/mortgage/?propertyId=7', 'Ипотечный калькулятор'],
    ['/customers/7/update', 'Клиенты'],
    ['/bank/banks/7/edit', 'Банки'],
    ['/locations/metro', 'Локации'],
    ['/property/dictionaries/window-views/3/edit', 'Справочники объектов'],
    ['/mortgage/calculations/12', 'Расчёты ипотеки'],
    ['/mortgage/trench', 'Траншевая ипотека'],
    ['/mortgage/trench-calculations/17', 'История траншей'],
    ['/customers/create', 'Добавить клиента'],
  ])('marks only the current section for %s', (initialRoute, sectionName) => {
    const queryClient = createTestQueryClient()
    queryClient.setQueryData(['session'], authenticatedSession)
    renderWithProviders(<Sidebar isOpen onClose={vi.fn()} />, {
      initialRoute,
      queryClient,
    })
    const navigation = screen.getByRole('navigation', { name: 'Разделы приложения' })
    const currentLinks = within(navigation).getAllByRole('link', { current: 'page' })
    expect(currentLinks).toHaveLength(1)
    expect(currentLinks[0]).toHaveAccessibleName(sectionName)
  })

  it('marks profile navigation while changing a password', () => {
    const queryClient = createTestQueryClient()
    queryClient.setQueryData(['session'], authenticatedSession)
    renderWithProviders(<Sidebar isOpen onClose={vi.fn()} />, { initialRoute: '/users/password/change', queryClient })
    expect(screen.getByRole('link', { name: 'Профиль' })).toHaveAttribute('aria-current', 'page')
  })

  it('keeps private navigation hidden for anonymous visitors', () => {
    renderWithProviders(<Sidebar isOpen onClose={vi.fn()} />)

    const sidebar = screen.getByRole('complementary', {
      name: 'Навигация по разделам',
    })
    expect(within(sidebar).getByText('Основное')).toBeInTheDocument()
    expect(within(sidebar).getByText('Недвижимость')).toBeInTheDocument()
    expect(within(sidebar).getByText('Справочники')).toBeInTheDocument()
    expect(within(sidebar).getByText('Расчёты')).toBeInTheDocument()
    expect(within(sidebar).getByRole('link', { name: 'Главная' })).toHaveAttribute(
      'href',
      '/',
    )
    expect(
      within(sidebar).getByRole('link', { name: 'Объекты недвижимости' }),
    ).toHaveAttribute('href', '/property')
    expect(
      within(sidebar).getByRole('link', { name: 'Группы компаний' }),
    ).toHaveAttribute('href', '/property/company-groups')
    expect(
      within(sidebar).getByRole('link', { name: 'Застройщики' }),
    ).toHaveAttribute('href', '/property/developers')
    expect(
      within(sidebar).getByRole('link', { name: 'Жилые комплексы' }),
    ).toHaveAttribute('href', '/property/complexes')
    expect(
      within(sidebar).getByRole('link', { name: 'Справочники объектов' }),
    ).toHaveAttribute('href', '/property/dictionaries/real-estate-types')
    expect(
      within(sidebar).getByRole('link', { name: 'Локации' }),
    ).toHaveAttribute('href', '/locations/regions')
    expect(
      within(sidebar).getByRole('link', { name: 'Банки' }),
    ).toHaveAttribute('href', '/bank')
    expect(
      within(sidebar).getByRole('link', { name: 'Ипотечные программы' }),
    ).toHaveAttribute('href', '/bank/mortgage-programs')
    expect(
      within(sidebar).getByRole('link', { name: 'Программы застройщиков' }),
    ).toHaveAttribute('href', '/bank/developer-programs')
    expect(
      within(sidebar).getByRole('link', { name: 'Ключевая ставка' }),
    ).toHaveAttribute('href', '/bank/key-rate')
    expect(
      within(sidebar).getByRole('link', { name: 'Ипотечный калькулятор' }),
    ).toHaveAttribute('href', '/mortgage')
    expect(
      within(sidebar).getByRole('link', { name: 'Траншевая ипотека' }),
    ).toHaveAttribute('href', '/mortgage/trench')
    const navigation = within(sidebar).getByRole('navigation', {
      name: 'Разделы приложения',
    })
    expect(within(navigation).getAllByRole('link')).toHaveLength(13)
    expect(within(sidebar).queryByText('Клиенты')).not.toBeInTheDocument()
    expect(within(sidebar).queryByText('Добавить клиента')).not.toBeInTheDocument()
    expect(within(sidebar).getByRole('link', { name: 'Войти' })).toHaveAttribute(
      'href',
      '/users/login',
    )
    expect(
      within(sidebar).getByRole('link', { name: 'Регистрация' }),
    ).toHaveAttribute('href', '/users/register')
  })

  it('shows private workflows and account actions for authenticated users', () => {
    const queryClient = createTestQueryClient()
    queryClient.setQueryData(['session'], authenticatedSession)

    renderWithProviders(<Sidebar isOpen onClose={vi.fn()} />, { queryClient })

    expect(screen.getByText('Работа с клиентами')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Добавить клиента' })).toHaveAttribute(
      'href',
      '/customers/create',
    )
    expect(screen.getByRole('link', { name: 'Клиенты' })).toHaveAttribute(
      'href',
      '/customers',
    )
    expect(
      screen.getByRole('link', { name: 'Расчёты ипотеки' }),
    ).toHaveAttribute('href', '/mortgage/calculations')
    expect(
      screen.getByRole('link', { name: 'Траншевая ипотека' }),
    ).toHaveAttribute('href', '/mortgage/trench')
    expect(screen.getByText('Анна Иванова')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Профиль' })).toHaveAttribute(
      'href',
      '/users/profile/edit',
    )
    expect(screen.getByRole('button', { name: 'Выйти' })).toBeEnabled()
  })
})
