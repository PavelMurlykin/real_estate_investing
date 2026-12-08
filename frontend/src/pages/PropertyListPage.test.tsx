import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import type { PropertyListResponse } from '@/api/schemas'
import { createTestQueryClient, renderWithProviders } from '@/test/render'

import { PropertyListPage } from './PropertyListPage'

const propertyList: PropertyListResponse = {
  page: 1,
  pageSize: 20,
  totalCount: 1,
  totalPages: 1,
  results: [
    {
      id: 1,
      city: 'Санкт-Петербург',
      developer: 'Северный девелопер',
      realEstateComplex: 'Белые ночи',
      building: '1',
      apartmentNumber: '101',
      layout: 'Евродвушка',
      decoration: 'Чистовая',
      area: '42.50',
      floor: 10,
      propertyCost: '12500000.00',
      detailUrl: '/property/1/',
    },
  ],
}

describe('PropertyListPage', () => {
  it('shows the effective locality and keeps geographic search in the URL', async () => {
    const queryClient = createTestQueryClient()
    const canonical = { ...propertyList, results: [{ ...propertyList.results[0],
      city: 'Стрельна', district: 'Петродворцовый район', region: 'Санкт-Петербург',
    }] }
    queryClient.setQueryData(['properties', ''], canonical)
    const fetchMock = vi.fn<typeof fetch>(async () => Response.json(canonical))
    vi.stubGlobal('fetch', fetchMock)
    renderWithProviders(<PropertyListPage />, { queryClient })
    const table = within(screen.getByRole('table'))
    expect(table.getByText('Стрельна')).toBeInTheDocument()
    expect(table.getByText(/Петродворцовый район · Санкт-Петербург/)).toBeInTheDocument()
    await userEvent.setup().type(screen.getByRole('searchbox', { name: 'Поиск' }), 'Стрельна')
    await waitFor(() => expect(fetchMock.mock.calls.some(([path]) => new URL(String(path), 'http://localhost').searchParams.get('search') === 'Стрельна')).toBe(true))
  })
  it('searches while typing and sorts the server selection through the column header', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockImplementation(async () => new Response(JSON.stringify(propertyList), {
      status: 200, headers: { 'Content-Type': 'application/json' },
    }))
    vi.stubGlobal('fetch', fetchMock)
    const queryClient = createTestQueryClient()
    queryClient.setQueryData(['properties', ''], propertyList)
    renderWithProviders(<PropertyListPage />, { queryClient })
    const search = screen.getByLabelText('Номер квартиры')
    await user.type(search, '101')
    await waitFor(() => expect(fetchMock.mock.calls.some(([path]) => String(path).includes('apartmentNumber=101'))).toBe(true))
    expect(search).toHaveFocus()
    expect(screen.queryByLabelText('Поиск по каталогу')).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Сортировка')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Стоимость' }))
    await waitFor(() => expect(fetchMock.mock.calls.some(([path]) => String(path).includes('ordering=propertyCost'))).toBe(true))
    expect(screen.getByRole('columnheader', { name: 'Стоимость' })).toHaveAttribute('aria-sort', 'ascending')
    await user.keyboard('{Enter}')
    await waitFor(() => expect(fetchMock.mock.calls.some(([path]) => String(path).includes('ordering=-propertyCost'))).toBe(true))
  })

  it('renders the paginated property contract in desktop and mobile views', () => {
    const queryClient = createTestQueryClient()
    queryClient.setQueryData(['properties', ''], propertyList)

    renderWithProviders(<PropertyListPage />, { queryClient })

    expect(screen.getByRole('heading', { name: 'Объекты недвижимости' })).toBeInTheDocument()
    expect(screen.getByText('Северный девелопер')).toBeInTheDocument()
    expect(screen.getAllByText('Белые ночи')).toHaveLength(2)
    expect(
      screen.getAllByText(
        (_, element) =>
          element?.textContent?.replace(/\s/g, '') === '12500000,00₽',
        { selector: 'strong' },
      ),
    ).toHaveLength(2)
    expect(screen.getByRole('table')).toHaveAccessibleName(
      'Список объектов недвижимости',
    )
    expect(
      screen.getAllByRole('link', { name: /Открыть квартиру 101/ })[0],
    ).toHaveAttribute('href', '/properties/1')
    expect(
      screen.getAllByRole('link', { name: /Рассчитать ипотеку/ })[0],
    ).toHaveAttribute(
      'href',
      '/mortgage?propertyId=1&propertyCost=12500000.00',
    )
  })

  it('restores exact filters as equal bounds and fetches independent range values', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn<typeof fetch>(async () => Response.json(propertyList))
    vi.stubGlobal('fetch', fetchMock)
    renderWithProviders(<PropertyListPage />, {
      initialRoute: '/?area=42.50&propertyCost=12500000&propertyCostTo=16800000&page=3',
    })

    const areaFrom = await screen.findByRole('spinbutton', { name: 'Площадь, м²: от' })
    expect(areaFrom).toHaveValue(42.5)
    expect(screen.getByRole('spinbutton', { name: 'Площадь, м²: до' })).toHaveValue(42.5)
    expect(screen.getByRole('spinbutton', { name: 'Стоимость, ₽: от' })).toHaveValue(null)
    expect(screen.getByRole('spinbutton', { name: 'Стоимость, ₽: до' })).toHaveValue(16800000)

    await user.clear(areaFrom)
    await user.type(screen.getByRole('spinbutton', { name: 'Стоимость, ₽: от' }), '5000000')
    await waitFor(() => expect(fetchMock.mock.calls.some(([path]) => {
      const { pathname, searchParams } = new URL(String(path), 'http://localhost')
      return pathname === '/api/v1/properties/' && !searchParams.has('page')
        && !searchParams.has('area') && !searchParams.has('areaFrom') && searchParams.get('areaTo') === '42.50'
        && !searchParams.has('propertyCost') && searchParams.get('propertyCostFrom') === '5000000'
        && searchParams.get('propertyCostTo') === '16800000'
    })).toBe(true))
  })

  it('shows an empty state with a reset action', () => {
    const queryClient = createTestQueryClient()
    queryClient.setQueryData(['properties', 'search=unknown'], {
      ...propertyList,
      totalCount: 0,
      totalPages: 0,
      results: [],
    })

    renderWithProviders(<PropertyListPage />, {
      initialRoute: '/?search=unknown',
      queryClient,
    })

    expect(
      screen.getByRole('heading', {
        name: 'По вашему запросу ничего не найдено',
      }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Сбросить' })).toBeInTheDocument()
    expect(screen.getByRole('searchbox', { name: 'Поиск' })).toHaveValue('unknown')
  })

  it('preserves the customer context in property and mortgage links', () => {
    const queryClient = createTestQueryClient()
    queryClient.setQueryData(['properties', ''], propertyList)

    renderWithProviders(<PropertyListPage />, {
      initialRoute: '/?customerId=12',
      queryClient,
    })

    expect(screen.getByRole('link', { name: 'К карточке клиента' }))
      .toHaveAttribute('href', '/customers/12')
    expect(
      screen.getAllByRole('link', { name: /Открыть квартиру 101/ })[0],
    ).toHaveAttribute('href', '/properties/1?customerId=12')
    expect(
      screen.getAllByRole('link', { name: /Рассчитать ипотеку/ })[0],
    ).toHaveAttribute(
      'href',
      '/mortgage?propertyId=1&propertyCost=12500000.00&customerId=12',
    )
  })
})
