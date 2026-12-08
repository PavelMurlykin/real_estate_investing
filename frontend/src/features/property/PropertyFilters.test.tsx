import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useLocation } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { renderWithProviders } from '@/test/render'
import { ResetFilters } from '@/shared/ui/ResetFilters'
import { PropertyFilters } from './PropertyFilters'

function Address() { return <output data-testid="address">{useLocation().search}</output> }

describe('PropertyFilters', () => {
  it('loads all reference filters automatically, clears only the chosen cascade and resets the full panel', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockImplementation(async () => new Response(JSON.stringify({
      page: 1, nextPage: null, totalCount: 2, selected: [{ id: 1, label: 'Москва' }],
      results: [{ id: 1, label: 'Москва' }, { id: 2, label: 'Тула' }],
    }), { status: 200, headers: { 'Content-Type': 'application/json' } }))
    vi.stubGlobal('fetch', fetchMock)
    renderWithProviders(<><PropertyFilters /><ResetFilters /><Address /></>, {
      initialRoute: '/?customerId=12&localityId=1&developer=2&realEstateComplex=3&building=4&layout=5&areaFrom=42.5&areaTo=55&page=3',
    })
    await waitFor(() => expect(new Set(fetchMock.mock.calls.map(([path]) => new URL(String(path), 'http://localhost').pathname)).size).toBe(5))
    expect(screen.queryByRole('button', { name: /варианты/ })).not.toBeInTheDocument()
    expect(screen.getAllByRole('combobox')).toHaveLength(7)
    const city = screen.getByRole('combobox', { name: 'Населённый пункт' })
    await waitFor(() => expect(city).toHaveValue('Москва'))
    await user.click(city)
    await user.click(screen.getByRole('option', { name: 'Все' }))
    const address = screen.getByTestId('address').textContent ?? ''
    const parameters = new URLSearchParams(address)
    expect(parameters.has('localityId')).toBe(false)
    expect(parameters.has('realEstateComplex')).toBe(false)
    expect(parameters.has('building')).toBe(false)
    expect(parameters.has('page')).toBe(false)
    expect(parameters.get('developer')).toBe('2')
    expect(parameters.get('layout')).toBe('5')
    expect(parameters.get('areaFrom')).toBe('42.5')
    expect(parameters.get('areaTo')).toBe('55')
    expect(parameters.get('customerId')).toBe('12')
    await user.click(city)
    await user.click(await screen.findByRole('option', { name: 'Тула' }))
    const changed = new URLSearchParams(screen.getByTestId('address').textContent ?? '')
    expect(changed.get('localityId')).toBe('2')
    expect(changed.has('realEstateComplex')).toBe(false)
    expect(changed.has('building')).toBe(false)
    expect(changed.get('layout')).toBe('5')
    await user.click(screen.getByRole('button', { name: 'Сбросить' }))
    expect(screen.getByTestId('address')).toHaveTextContent('?customerId=12')
    expect(screen.getByLabelText('Площадь, м²: от')).toHaveValue(null)
    expect(screen.getByLabelText('Площадь, м²: до')).toHaveValue(null)
  })
})
