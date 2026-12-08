import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import type {
  RealEstateComplexDetail,
  RealEstateComplexOptions,
  Session,
} from '@/api/schemas'
import { createTestQueryClient, renderWithProviders } from '@/test/render'

import { RealEstateComplexFormPage } from './RealEstateComplexFormPage'

const managerSession: Session = {
  isAuthenticated: true,
  user: {
    id: 1,
    displayName: 'Модератор',
    email: 'moderator@example.com',
    agencyName: '',
  },
  capabilities: {
    manageCatalogs: true,
    syncExternalData: false,
    viewPrivateRecords: true,
    viewAllPrivateRecords: false,
  },
}

const formOptions: RealEstateComplexOptions = {
  regions: [{ id: 1, name: 'Ленинградская область' }],
  cities: [{ id: 2, name: 'Санкт-Петербург' }],
  districts: [{ id: 3, name: 'Петроградский' }],
  developers: [{ id: 4, label: 'Северный девелопер' }],
  realEstateClasses: [{ id: 5, name: 'Бизнес' }],
  realEstateTypes: [{ id: 6, name: 'Квартира' }],
  transportAccessibilityTypes: [{ id: 8, name: 'Пешком' }],
  metroStations: [{
    id: 7,
    station: 'Петроградская',
    line: 'Синяя',
    lineColor: '#0055aa',
  }],
  quarters: [
    { value: 1, label: 'I кв.' },
    { value: 2, label: 'II кв.' },
    { value: 3, label: 'III кв.' },
    { value: 4, label: 'IV кв.' },
  ],
  truncated: {
    regions: false,
    cities: false,
    districts: false,
    developers: false,
    realEstateClasses: false,
    realEstateTypes: false,
    transportAccessibilityTypes: false,
    metroStations: false,
  },
}

const savedComplex: RealEstateComplexDetail = {
  hasRetainedTerritory: true,
  id: 99,
  name: 'Новый квартал',
  description: '',
  developerId: 4,
  developer: { id: 4, name: 'Северный девелопер', label: 'Северный девелопер' },
  regionId: 1,
  region: 'Ленинградская область',
  cityId: 2,
  city: 'Санкт-Петербург',
  districtId: 3,
  district: 'Петроградский',
  realEstateClassId: 5,
  realEstateClass: 'Бизнес',
  realEstateTypeId: 6,
  realEstateType: 'Квартира',
  mapUrl: null,
  presentationUrl: null,
  investmentPotential: '',
  photoUrl: null,
  buildings: [{
    id: 10,
    number: '1',
    address: null,
    commissioningDate: null,
    commissioningYear: null,
    commissioningQuarter: null,
    commissioning: null,
    keyHandoverDate: null,
    keyHandoverYear: null,
    keyHandoverQuarter: null,
    keyHandover: null,
    propertyCount: 0,
    isActive: true,
  }],
  metroAvailability: [{
    id: 11,
    metroId: 7,
    station: 'Петроградская',
    line: 'Синяя',
    lineColor: '#0055aa',
    transportAccessibilityTypeId: 8,
    transportAccessibilityType: 'Пешком',
    walkingTimeMinutes: 10,
    isActive: true,
  }],
  isActive: true,
  createdAt: '2026-09-11T10:00:00+03:00',
  updatedAt: '2026-09-11T10:00:00+03:00',
  legacyDetailUrl: '/property/complexes/99/',
  legacyEditUrl: '/property/complexes/99/update/',
  legacyDeleteUrl: '/property/complexes/99/delete/',
}

function createManagerQueryClient() {
  const queryClient = createTestQueryClient()
  queryClient.setQueryData(['session'], managerSession)
  const localities = [
    { id: 501, label: 'г. Пушкин · Санкт-Петербург', regionLocationId: 11, districtLocationId: 21 },
    { id: 502, label: 'п. Стрельна · Санкт-Петербург', regionLocationId: 11, districtLocationId: 22 },
  ]
  const cacheLocations = (filters: string, options: typeof localities | { id: number, label: string, regionId?: number }[]) => {
    for (const selected of ['', '11', '21', '22', '501', '502']) {
      queryClient.setQueryData(['catalog-options', 'locations', filters, '', selected], {
        pages: [{ results: options, selected: options.filter((option) => String(option.id) === selected), page: 1, totalCount: options.length, nextPage: null }],
        pageParams: [1],
      })
    }
  }
  cacheLocations('category=region', [{ id: 11, label: 'Санкт-Петербург' }])
  for (const parent of ['', '&regionId=11']) {
    cacheLocations(`category=district${parent}`, [
      { id: 21, label: 'Пушкинский район', regionId: 11 }, { id: 22, label: 'Петродворцовый район', regionId: 11 },
    ])
  }
  for (const region of ['', '&regionId=11']) {
    cacheLocations(`activeOnly=true&category=locality&includeContext=true${region}`, localities)
    for (const district of [21, 22]) {
      cacheLocations(`activeOnly=true&category=locality&includeContext=true${region}&relatedToId=${district}`,
        localities.filter((location) => location.districtLocationId === district))
    }
  }
  queryClient.setQueryData(['catalog-options', 'metro', '', '', ''], {
    pages: [{ results: [{ id: 7, label: 'Петроградская · Синяя' }], selected: [], page: 1, totalCount: 1, nextPage: null }], pageParams: [1],
  })
  queryClient.setQueryData(['catalog-options', 'metro', '', '', '7'], {
    pages: [{ results: [{ id: 7, label: 'Петроградская · Синяя' }], selected: [], page: 1, totalCount: 1, nextPage: null }], pageParams: [1],
  })

  for (const queryString of ['canonicalLocations=true']) {
    queryClient.setQueryData(
      ['real-estate-complex-options', queryString],
      formOptions,
    )
  }
  return queryClient
}

function renderCreateForm() {
  return renderWithProviders(
    <Routes>
      <Route path="/property/complexes/create" element={<RealEstateComplexFormPage />} />
      <Route path="/property/complexes/:complexId" element={<h1>ЖК сохранён</h1>} />
    </Routes>,
    { initialRoute: '/property/complexes/create', queryClient: createManagerQueryClient() },
  )
}

function mockPhotoPreviews() {
  vi.stubGlobal('URL', class extends URL {
    static createObjectURL = vi.fn(() => 'blob:test-photo')
    static revokeObjectURL = vi.fn()
  })
}

function renderEditForm(overrides: Partial<RealEstateComplexDetail> = {}) {
  const queryClient = createManagerQueryClient()
  queryClient.setQueryData(['real-estate-complex', 99], {
    ...savedComplex, ...overrides, photoUrl: '/media/first.jpg', photos: [
      { id: 31, url: '/media/first.jpg', isPrimary: true },
      { id: 32, url: '/media/second.jpg', isPrimary: false },
    ],
  })
  return renderWithProviders(<Routes>
    <Route path="/property/complexes/:complexId/update" element={<RealEstateComplexFormPage />} />
    <Route path="/property/complexes/:complexId" element={<h1>ЖК сохранён</h1>} />
  </Routes>, { initialRoute: '/property/complexes/99/update', queryClient })
}

async function chooseOption(user: ReturnType<typeof userEvent.setup>, label: string, option: string) {
  await user.click(screen.getByRole('combobox', { name: label }))
  await user.click(screen.getByRole('option', { name: option }))
}

async function fillRequiredFields(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText('Название ЖК *'), 'Новый квартал')
  await chooseOption(user, 'Застройщик *', 'Северный девелопер')
  await chooseOption(user, 'Класс ЖК *', 'Бизнес')
  await chooseOption(user, 'Тип недвижимости *', 'Квартира')
  await chooseOption(user, 'Населённый пункт *', 'г. Пушкин · Санкт-Петербург')
  await user.type(screen.getByLabelText('Номер корпуса 1 *'), '1')
  await user.click(screen.getByRole('button', { name: 'Добавить станцию' }))
  await chooseOption(user, 'Станция метро 1 *', 'Петроградская · Синяя')
  await chooseOption(user, 'Способ *', 'Пешком')
  await user.type(screen.getByLabelText('Время, мин. *'), '10')
}

describe('RealEstateComplexFormPage', () => {
  it('uses canonical IDs to prefill and change territory without dropping metro or building rows', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockResolvedValue(Response.json(savedComplex))
    vi.stubGlobal('fetch', fetchMock)
    renderEditForm({
      regionLocationId: 11, districtLocationId: 21, localityId: 501,
      location: { id: 501, name: 'Пушкин', label: 'г. Пушкин · Санкт-Петербург', type: 'Город', category: 'locality',
        regionId: 11, parentId: 21, region: 'Санкт-Петербург', parent: 'Пушкинский район', needsReview: false, isActive: true },
    })
    expect(screen.getByRole('combobox', { name: 'Регион' })).toHaveValue('Санкт-Петербург')
    expect(screen.getByRole('combobox', { name: 'Административный район' })).toHaveValue('Пушкинский район')
    await chooseOption(user, 'Административный район', 'Петродворцовый район')
    expect(screen.getByRole('combobox', { name: 'Населённый пункт *' })).toHaveValue('')
    await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
    expect(screen.getByText('Выберите населённый пункт.')).toBeInTheDocument()
    expect(fetchMock).not.toHaveBeenCalled()
    await chooseOption(user, 'Населённый пункт *', 'п. Стрельна · Санкт-Петербург')
    await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
    expect(await screen.findByRole('heading', { name: 'ЖК сохранён' })).toBeInTheDocument()
    const body = fetchMock.mock.calls[0][1].body as FormData
    expect(body.get('regionLocationId')).toBe('11')
    expect(body.get('districtLocationId')).toBe('22')
    expect(body.get('locationId')).toBe('502')
    expect(body.has('districtId')).toBe(false)
    expect(body.has('cityId')).toBe(false)
    expect(JSON.parse(String(body.get('buildings')))[0].id).toBe(10)
    expect(JSON.parse(String(body.get('metroAvailability')))[0].id).toBe(11)
  })

  it('does not refine a coarse territory implicitly when saving other fields', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockResolvedValue(Response.json(savedComplex))
    vi.stubGlobal('fetch', fetchMock)
    renderEditForm({
      regionLocationId: 11, districtLocationId: 21, localityId: 11,
      location: { id: 21, name: 'Пушкинский район', label: 'Пушкинский район', type: 'Район', category: 'district',
        regionId: 11, parentId: 11, region: 'Санкт-Петербург', parent: 'Санкт-Петербург', needsReview: false, isActive: true },
    })
    expect(screen.getByRole('combobox', { name: 'Населённый пункт' })).toHaveValue('')
    expect(screen.getByText(/Населённый пункт пока не уточнён/)).toBeInTheDocument()
    await user.type(screen.getByLabelText('Описание'), 'Уточнено описание')
    await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
    expect(await screen.findByRole('heading', { name: 'ЖК сохранён' })).toBeInTheDocument()
    const body = fetchMock.mock.calls[0][1].body as FormData
    expect(body.has('locationId')).toBe(false)
    expect(body.has('districtId')).toBe(false)
    expect(body.get('districtLocationId')).toBe('21')
  })

  it('clears dependent territory fields when the region changes', async () => {
    const user = userEvent.setup()
    renderCreateForm()
    await chooseOption(user, 'Населённый пункт *', 'г. Пушкин · Санкт-Петербург')
    expect(screen.getByRole('combobox', { name: 'Регион' })).toHaveValue('Санкт-Петербург')
    expect(screen.getByRole('combobox', { name: 'Административный район' })).toHaveValue('Пушкинский район')
    await chooseOption(user, 'Регион', 'Не выбрано')
    expect(screen.getByRole('combobox', { name: 'Административный район' })).toHaveValue('')
    expect(screen.getByRole('combobox', { name: 'Населённый пункт *' })).toHaveValue('')
  })
  it('keeps existing metro and legacy bindings while adding a precise locality', async () => {
    const user = userEvent.setup()
    renderEditForm()
    expect(screen.queryByRole('combobox', { name: 'Район *' })).not.toBeInTheDocument()
    await chooseOption(user, 'Населённый пункт', 'г. Пушкин · Санкт-Петербург')
    expect(screen.getByRole('combobox', { name: 'Станция метро 1 *' })).toHaveValue('Петроградская · Синяя')
  })

  it('filters and saves a quarter using the same editable dropdown', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockResolvedValue(Response.json(savedComplex))
    vi.stubGlobal('fetch', fetchMock)
    renderEditForm()
    const quarter = screen.getByRole('combobox', { name: 'Квартал ввода' })
    await user.click(quarter)
    await user.type(quarter, 'II кв.')
    await user.keyboard('{Enter}')
    expect(quarter).toHaveValue('II кв.')
    await user.type(screen.getByLabelText('Год ввода'), '2028')
    await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
    expect(await screen.findByRole('heading', { name: 'ЖК сохранён' })).toBeInTheDocument()
    const body = fetchMock.mock.calls[0][1].body as FormData
    expect(JSON.parse(String(body.get('buildings')))[0]).toEqual(expect.objectContaining({ commissioningYear: 2028, commissioningQuarter: 2 }))
  })

  it('defers deletion until save and selects the next remaining photo as main', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockResolvedValue(Response.json(savedComplex))
    vi.stubGlobal('fetch', fetchMock)
    renderEditForm()
    await user.click(screen.getByRole('button', { name: 'Удалить фото 1' }))
    expect(screen.getByRole('radio', { name: 'Главное фото 1' })).toBeDisabled()
    expect(screen.getByRole('radio', { name: 'Главное фото 2' })).toBeChecked()
    expect(screen.getByRole('button', { name: 'Восстановить фото 1' })).toBeInTheDocument()
    expect(fetchMock).not.toHaveBeenCalled()
    await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
    expect(await screen.findByRole('heading', { name: 'ЖК сохранён' })).toBeInTheDocument()
    const body = fetchMock.mock.calls[0][1].body as FormData
    expect(JSON.parse(String(body.get('removedPhotoIds')))).toEqual([31])
    expect(body.get('primaryPhotoId')).toBe('32')
  })

  it('allows deleting all photos and undoing a removal before saving', async () => {
    const user = userEvent.setup()
    renderEditForm()
    await user.click(screen.getByRole('button', { name: 'Удалить фото 2' }))
    expect(screen.getByRole('radio', { name: 'Главное фото 1' })).toBeChecked()
    await user.click(screen.getByRole('button', { name: 'Удалить фото 1' }))
    expect(screen.getByRole('status')).toHaveTextContent('Фотографий не останется.')
    expect(screen.getAllByRole('radio').every((radio) => !(radio as HTMLInputElement).checked)).toBe(true)
    await user.click(screen.getByRole('button', { name: 'Восстановить фото 1' }))
    expect(screen.getByRole('radio', { name: 'Главное фото 1' })).toBeChecked()
    expect(screen.getByRole('radio', { name: 'Главное фото 1' })).toBeEnabled()
    expect(screen.getByRole('status')).toHaveTextContent('Будет удалено фото: 1.')
  })

  it('selects a queued upload when all existing photos are removed', async () => {
    const user = userEvent.setup()
    mockPhotoPreviews()
    const fetchMock = vi.fn().mockResolvedValue(Response.json(savedComplex))
    vi.stubGlobal('fetch', fetchMock)
    renderEditForm()
    const file = new File(['new'], 'new.jpg', { type: 'image/jpeg' })
    await user.upload(screen.getByLabelText('Добавить фотографии'), file)
    await user.click(screen.getByRole('button', { name: 'Удалить фото 1' }))
    await user.click(screen.getByRole('button', { name: 'Удалить фото 2' }))
    expect(screen.getByRole('radio', { name: 'Главное фото 3' })).toBeChecked()
    await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
    expect(await screen.findByRole('heading', { name: 'ЖК сохранён' })).toBeInTheDocument()
    const body = fetchMock.mock.calls[0][1].body as FormData
    expect(JSON.parse(String(body.get('removedPhotoIds')))).toEqual([31, 32])
    expect(body.get('primaryPhotoIndex')).toBe('0')
    expect(body.getAll('photos')).toEqual([file])
  })

  it('preserves pending deletions after an API error and allows undo', async () => {
    const user = userEvent.setup()
    vi.stubGlobal('fetch', vi.fn(async () => Response.json({ removedPhotoIds: ['Фотография недоступна.'] }, { status: 400 })))
    renderEditForm()
    await user.click(screen.getByRole('button', { name: 'Удалить фото 1' }))
    await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Фотография недоступна.')
    expect(screen.getByRole('radio', { name: 'Главное фото 2' })).toBeChecked()
    await user.click(screen.getByRole('button', { name: 'Восстановить фото 1' }))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Удалить фото 1' })).toBeInTheDocument()
  })

  it('previews multiple photos and creates the complex with the chosen main image in one request', async () => {
    const user = userEvent.setup()
    mockPhotoPreviews()
    const fetchMock = vi.fn().mockResolvedValue(Response.json(savedComplex, { status: 201 }))
    vi.stubGlobal('fetch', fetchMock)
    renderCreateForm()
    await fillRequiredFields(user)
    const files = [new File(['first'], 'first.jpg', { type: 'image/jpeg' }), new File(['second'], 'second.jpg', { type: 'image/jpeg' })]
    await user.upload(screen.getByLabelText('Добавить фотографии'), files)
    expect(screen.getAllByRole('img')).toHaveLength(2)
    await user.click(screen.getByRole('radio', { name: 'Главное фото 2' }))
    await user.click(screen.getByRole('button', { name: 'Создать ЖК' }))
    expect(await screen.findByRole('heading', { name: 'ЖК сохранён' })).toBeInTheDocument()
    const writes = fetchMock.mock.calls.filter(([, options]) => options?.method === 'POST')
    expect(writes).toHaveLength(1)
    const body = writes[0][1].body as FormData
    expect(body.getAll('photos')).toEqual(files)
    expect(body.get('primaryPhotoIndex')).toBe('1')
    expect(URL.revokeObjectURL).toHaveBeenCalledTimes(2)
  })

  it('selects an existing main photo in the edit form and saves it with other changes', async () => {
    const user = userEvent.setup()
    const queryClient = createManagerQueryClient()
    queryClient.setQueryData(['real-estate-complex', 99], {
      ...savedComplex, photoUrl: '/media/first.jpg', photos: [
        { id: 31, url: '/media/first.jpg', isPrimary: true },
        { id: 32, url: '/media/second.jpg', isPrimary: false },
      ],
    })
    const fetchMock = vi.fn().mockResolvedValue(Response.json(savedComplex))
    vi.stubGlobal('fetch', fetchMock)
    renderWithProviders(<Routes>
      <Route path="/property/complexes/:complexId/update" element={<RealEstateComplexFormPage />} />
      <Route path="/property/complexes/:complexId" element={<h1>ЖК сохранён</h1>} />
    </Routes>, { initialRoute: '/property/complexes/99/update', queryClient })
    await user.click(screen.getByRole('radio', { name: 'Главное фото 2' }))
    expect(fetchMock).not.toHaveBeenCalled()
    await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
    expect(await screen.findByRole('heading', { name: 'ЖК сохранён' })).toBeInTheDocument()
    expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/complexes/99/')
    expect((fetchMock.mock.calls[0][1].body as FormData).get('primaryPhotoId')).toBe('32')
  })

  it('retains selected files and the main choice when the server rejects an upload', async () => {
    const user = userEvent.setup()
    mockPhotoPreviews()
    vi.stubGlobal('fetch', vi.fn(async () => Response.json({ photos: ['Недопустимое изображение.'] }, { status: 400 })))
    renderCreateForm()
    await fillRequiredFields(user)
    await user.upload(screen.getByLabelText('Добавить фотографии'), new File(['broken'], 'broken.jpg', { type: 'image/jpeg' }))
    await user.click(screen.getByRole('button', { name: 'Создать ЖК' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Недопустимое изображение.')
    expect(screen.getByRole('radio', { name: 'Главное фото 1' })).toBeChecked()
    expect((screen.getByLabelText('Добавить фотографии') as HTMLInputElement).files).toHaveLength(1)
  })

  it('does not expose mutations to users without catalog permissions', () => {
    renderWithProviders(
      <Routes>
        <Route path="/property/complexes/create" element={<RealEstateComplexFormPage />} />
      </Routes>,
      { initialRoute: '/property/complexes/create' },
    )

    expect(screen.getByRole('heading', { name: 'Недостаточно прав' }))
      .toBeInTheDocument()
  })

  it('creates a complete complex through multipart API', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(savedComplex), {
        status: 201,
        headers: { 'Content-Type': 'application/json' },
      }),
    )
    vi.stubGlobal('fetch', fetchMock)
    renderCreateForm()

    await fillRequiredFields(user)
    await user.click(screen.getByRole('button', { name: 'Создать ЖК' }))

    expect(await screen.findByRole('heading', { name: 'ЖК сохранён' }))
      .toBeInTheDocument()
    const [requestPath, requestOptions] = fetchMock.mock.calls[0] as [
      string,
      RequestInit,
    ]
    expect(requestPath).toBe('/api/v1/complexes/')
    expect(requestOptions.method).toBe('POST')
    const formData = requestOptions.body as FormData
    expect(formData.get('name')).toBe('Новый квартал')
    expect(formData.get('regionLocationId')).toBe('11')
    expect(formData.get('districtLocationId')).toBe('21')
    expect(formData.get('locationId')).toBe('501')
    expect(formData.has('districtId')).toBe(false)
    expect(JSON.parse(String(formData.get('buildings')))).toEqual([
      expect.objectContaining({ number: '1' }),
    ])
    expect(JSON.parse(String(formData.get('metroAvailability')))).toEqual([
      expect.objectContaining({ metroId: 7, walkingTimeMinutes: 10 }),
    ])
  })

  it('shows the authoritative API name error without clearing the form', async () => {
    const user = userEvent.setup()
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      new Response(JSON.stringify({
        name: ['ЖК с таким названием у застройщика уже существует.'],
      }), {
        status: 400,
        headers: { 'Content-Type': 'application/json' },
      }),
    ))
    renderCreateForm()

    await fillRequiredFields(user)
    await user.click(screen.getByRole('button', { name: 'Создать ЖК' }))

    expect(await screen.findByText(
      'ЖК с таким названием у застройщика уже существует.',
    )).toBeInTheDocument()
    expect(screen.getByLabelText(/^Название ЖК \*/)).toHaveValue('Новый квартал')
  })
})
