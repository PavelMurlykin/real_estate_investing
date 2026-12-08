import { Notice } from '@/shared/ui/Notice'
import { RemoteSelect } from '@/shared/ui/RemoteSelect'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { FormEvent } from 'react'
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { ApiError } from '@/api/client'
import {
  createRealEstateComplex,
  realEstateComplexDetailQueryOptions,
  realEstateComplexOptionsQueryOptions,
  sessionQueryOptions,
  updateRealEstateComplex,
} from '@/api/queries'
import { RealEstateComplexBuildingEditor } from '@/features/realEstateComplex/RealEstateComplexBuildingEditor'
import { ComplexPhotoEditor } from '@/features/realEstateComplex/ComplexPhotoEditor'
import { RealEstateComplexMetroEditor } from '@/features/realEstateComplex/RealEstateComplexMetroEditor'
import {
  createBuildingRowsFromDetail,
  createEmptyBuildingRow,
  createEmptyMetroRow,
  createMetroRowsFromDetail,
} from '@/features/realEstateComplex/formTypes'
import type {
  BuildingFormRow,
  MetroAvailabilityFormRow,
} from '@/features/realEstateComplex/formTypes'
import { useDocumentTitle } from '@/shared/lib/useDocumentTitle'
import { EmptyState, ErrorState, PageLoadingState } from '@/shared/ui/AsyncState'

type ComplexFormState = {
  name: string
  description: string
  developerId: string
  regionLocationId: string
  districtLocationId: string
  locationId: string
  realEstateClassId: string
  realEstateTypeId: string
  mapLink: string
  presentationLink: string
  investmentPotential: string
  isActive: boolean
}

type FieldErrors = Record<string, string>

const emptyFormState: ComplexFormState = {
  name: '',
  description: '',
  developerId: '',
  regionLocationId: '',
  districtLocationId: '',
  locationId: '',
  realEstateClassId: '',
  realEstateTypeId: '',
  mapLink: '',
  presentationLink: '',
  investmentPotential: '',
  isActive: true,
}

function optionalInteger(value: string) {
  return value ? Number(value) : null
}

function findFirstError(value: unknown): string | undefined {
  if (typeof value === 'string') return value
  if (Array.isArray(value)) {
    for (const item of value) {
      const message = findFirstError(item)
      if (message) return message
    }
  }
  if (value && typeof value === 'object') {
    for (const item of Object.values(value)) {
      const message = findFirstError(item)
      if (message) return message
    }
  }
  return undefined
}

function parseApiErrors(error: unknown): FieldErrors {
  if (!(error instanceof ApiError) || !error.details
    || typeof error.details !== 'object' || Array.isArray(error.details)) {
    return { form: 'Не удалось сохранить жилой комплекс. Повторите попытку.' }
  }
  const errors: FieldErrors = {}
  Object.entries(error.details).forEach(([fieldName, value]) => {
    const message = findFirstError(value)
    if (message) errors[fieldName] = message
  })
  return Object.keys(errors).length
    ? errors
    : { form: 'Не удалось сохранить жилой комплекс. Повторите попытку.' }
}

function validateForm(
  formState: ComplexFormState,
  buildingRows: BuildingFormRow[],
  metroRows: MetroAvailabilityFormRow[],
  canPreserveLocation: boolean,
) {
  const errors: FieldErrors = {}
  if (!formState.name.trim()) errors.name = 'Укажите название ЖК.'
  if (!formState.developerId) errors.developerId = 'Выберите застройщика.'
  if (!formState.locationId && !canPreserveLocation) errors.locationId = 'Выберите населённый пункт.'
  if (!formState.realEstateClassId) {
    errors.realEstateClassId = 'Выберите класс ЖК.'
  }
  if (!formState.realEstateTypeId) {
    errors.realEstateTypeId = 'Выберите тип недвижимости.'
  }
  const buildingNumbers = buildingRows.map((row) => row.number.trim().toLowerCase())
  if (buildingRows.some((row) => !row.number.trim())) {
    errors.buildings = 'У каждого корпуса должен быть номер.'
  } else if (new Set(buildingNumbers).size !== buildingNumbers.length) {
    errors.buildings = 'Номера корпусов не должны повторяться.'
  } else if (buildingRows.some((row) => (
    Boolean(row.commissioningYear) !== Boolean(row.commissioningQuarter)
    || Boolean(row.keyHandoverYear) !== Boolean(row.keyHandoverQuarter)
  ))) {
    errors.buildings = 'Для квартального срока укажите год и квартал.'
  }
  const metroIdentifiers = metroRows.map((row) => row.metroId)
  if (metroRows.some((row) => (
    !row.metroId
    || !row.transportAccessibilityTypeId
    || Number(row.walkingTimeMinutes) <= 0
  ))) {
    errors.metroAvailability = 'Заполните станцию, способ и время для каждой строки.'
  } else if (new Set(metroIdentifiers).size !== metroIdentifiers.length) {
    errors.metroAvailability = 'Одна станция не может быть добавлена дважды.'
  }
  return errors
}

function FieldError({ id, message }: { id: string, message?: string }) {
  return message
    ? <span className="field-error" id={id}>{message}</span>
    : null
}

export function RealEstateComplexFormPage() {
  const { complexId = '' } = useParams()
  const complexIdentifier = Number(complexId)
  const isEditing = complexId !== ''
  const hasValidIdentifier = !isEditing || (
    Number.isInteger(complexIdentifier) && complexIdentifier > 0
  )
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const sessionQuery = useQuery(sessionQueryOptions)
  const complexQuery = useQuery({
    ...realEstateComplexDetailQueryOptions(complexIdentifier),
    enabled: isEditing && hasValidIdentifier,
  })
  const [formState, setFormState] = useState(emptyFormState)
  const [buildingRows, setBuildingRows] = useState<BuildingFormRow[]>([
    createEmptyBuildingRow(),
  ])
  const [metroRows, setMetroRows] = useState<MetroAvailabilityFormRow[]>([])
  const [photos, setPhotos] = useState<File[]>([])
  const [primarySelection, setPrimarySelection] = useState('')
  const [removedPhotoKeys, setRemovedPhotoKeys] = useState<string[]>([])
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const hasInitialized = useRef(false)
  const [locationChanged, setLocationChanged] = useState(false)
  const canPreserveLocation = isEditing && !locationChanged
    && Boolean(complexQuery.data?.location || complexQuery.data?.hasRetainedTerritory)
  const optionsQuery = useQuery(realEstateComplexOptionsQueryOptions())
  const mutation = useMutation({
    mutationFn: (formData: FormData) => isEditing
      ? updateRealEstateComplex(complexIdentifier, formData)
      : createRealEstateComplex(formData),
    onSuccess: async (savedComplex) => {
      await queryClient.invalidateQueries({
        queryKey: ['real-estate-complexes'],
      })
      await queryClient.invalidateQueries({ queryKey: ['overview'] })
      await queryClient.invalidateQueries({ queryKey: ['homepage-complexes'] })
      await Promise.all([
        ['properties'], ['property'], ['catalog-options'], ['complex-locations', savedComplex.id],
      ].map((queryKey) => queryClient.invalidateQueries({ queryKey })))
      queryClient.setQueryData(
        ['real-estate-complex', savedComplex.id],
        savedComplex,
      )
      navigate(`/property/complexes/${savedComplex.id}`)
    },
    onError: (error) => setFieldErrors(parseApiErrors(error)),
  })
  useDocumentTitle(isEditing ? 'Редактирование ЖК' : 'Новый жилой комплекс')

  useEffect(() => {
    if (!isEditing || !complexQuery.data || hasInitialized.current) return
    const realEstateComplex = complexQuery.data
    setFormState({
      name: realEstateComplex.name,
      description: realEstateComplex.description ?? '',
      developerId: realEstateComplex.developerId.toString(),
      regionLocationId: (realEstateComplex.regionLocationId ?? realEstateComplex.location?.regionId)?.toString() ?? '',
      districtLocationId: realEstateComplex.districtLocationId?.toString() ?? '',
      locationId: realEstateComplex.location && (
        realEstateComplex.location.category === 'locality'
        || realEstateComplex.localityId === realEstateComplex.location.id
      ) ? String(realEstateComplex.location.id) : '',
      realEstateClassId: realEstateComplex.realEstateClassId.toString(),
      realEstateTypeId: realEstateComplex.realEstateTypeId.toString(),
      mapLink: realEstateComplex.mapUrl ?? '',
      presentationLink: realEstateComplex.presentationUrl ?? '',
      investmentPotential: realEstateComplex.investmentPotential ?? '',
      isActive: realEstateComplex.isActive,
    })
    setBuildingRows(createBuildingRowsFromDetail(realEstateComplex))
    setMetroRows(createMetroRowsFromDetail(realEstateComplex))
    hasInitialized.current = true
  }, [complexQuery.data, isEditing])

  const updateField = <FieldName extends keyof ComplexFormState>(
    fieldName: FieldName,
    value: ComplexFormState[FieldName],
  ) => {
    setFormState((current) => ({ ...current, [fieldName]: value }))
    setFieldErrors((current) => ({ ...current, [fieldName]: '' }))
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (mutation.isPending) return
    const errors = validateForm(formState, buildingRows, metroRows, canPreserveLocation)
    setFieldErrors(errors)
    if (Object.keys(errors).length) return

    const formData = new FormData()
    formData.append('name', formState.name.trim())
    formData.append('description', formState.description.trim())
    formData.append('developerId', formState.developerId)
    if (formState.regionLocationId) formData.append('regionLocationId', formState.regionLocationId)
    if (formState.districtLocationId) formData.append('districtLocationId', formState.districtLocationId)
    if (formState.locationId) formData.append('locationId', formState.locationId)
    formData.append('realEstateClassId', formState.realEstateClassId)
    formData.append('realEstateTypeId', formState.realEstateTypeId)
    formData.append('mapLink', formState.mapLink.trim())
    formData.append('presentationLink', formState.presentationLink.trim())
    formData.append('investmentPotential', formState.investmentPotential.trim())
    formData.append('isActive', String(formState.isActive))
    formData.append('buildings', JSON.stringify(buildingRows.map((row) => ({
      ...(row.id ? { id: row.id } : {}),
      number: row.number.trim(),
      address: row.address.trim() || null,
      commissioningDate: row.commissioningDate || null,
      commissioningYear: optionalInteger(row.commissioningYear),
      commissioningQuarter: optionalInteger(row.commissioningQuarter),
      keyHandoverDate: row.keyHandoverDate || null,
      keyHandoverYear: optionalInteger(row.keyHandoverYear),
      keyHandoverQuarter: optionalInteger(row.keyHandoverQuarter),
      isActive: row.isActive,
    }))))
    formData.append('metroAvailability', JSON.stringify(metroRows.map((row) => ({
      ...(row.id ? { id: row.id } : {}),
      metroId: Number(row.metroId),
      transportAccessibilityTypeId: Number(
        row.transportAccessibilityTypeId,
      ),
      walkingTimeMinutes: Number(row.walkingTimeMinutes),
      isActive: row.isActive,
    }))))
    photos.forEach((photo) => formData.append('photos', photo))
    const removedPhotoIds = removedPhotoKeys.filter((key) => key !== 'existing:legacy')
      .map((key) => Number(key.slice(9)))
    if (removedPhotoIds.length) formData.append('removedPhotoIds', JSON.stringify(removedPhotoIds))
    if (removedPhotoKeys.includes('existing:legacy')) formData.append('clearPhoto', 'true')
    if (primarySelection.startsWith('new:')) {
      formData.append('primaryPhotoIndex', primarySelection.slice(4))
    } else if (primarySelection.startsWith('existing:') && primarySelection !== 'existing:legacy') {
      formData.append('primaryPhotoId', primarySelection.slice(9))
    }
    mutation.mutate(formData)
  }

  if (!hasValidIdentifier) {
    return (
      <EmptyState
        title="Жилой комплекс не найден"
        description="Проверьте адрес страницы и вернитесь к списку."
        action={<Link className="button button--secondary" to="/property/complexes">К списку</Link>}
      />
    )
  }
  if (sessionQuery.isLoading || (isEditing && complexQuery.isLoading)) {
    return <PageLoadingState />
  }
  if (sessionQuery.isError) return <ErrorState title="Не удалось проверить вход" isRetrying={sessionQuery.isFetching} onRetry={() => sessionQuery.refetch()} />
  if (!sessionQuery.data?.capabilities.manageCatalogs) {
    return (
      <EmptyState
        title="Недостаточно прав"
        description="Создавать и изменять жилые комплексы могут только модераторы."
        action={<Link className="button button--secondary" to="/property/complexes">К списку</Link>}
      />
    )
  }
  if ((isEditing && (complexQuery.isError || !complexQuery.data))
    || optionsQuery.isError) {
    return <ErrorState onRetry={() => Promise.all([
      ...(isEditing ? [complexQuery.refetch()] : []), optionsQuery.refetch(),
    ])} />
  }
  if (optionsQuery.isLoading || !optionsQuery.data) return <PageLoadingState />

  const options = optionsQuery.data
  const optionsTruncated = Object.values(options.truncated).some(Boolean)

  return (
    <div className="page-stack complex-form-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Недвижимость</span>
          <h1>{isEditing ? 'Редактирование ЖК' : 'Новый жилой комплекс'}</h1>
          <p>Основные сведения, локация, корпуса и доступность метро.</p>
        </div>
        <div className="page-header__actions">
          <Link className="button button--secondary" to="/property/complexes">
            Отмена
          </Link>
        </div>
      </header>

      <form className="customer-form complex-form" noValidate onSubmit={handleSubmit}>
        <section className="customer-form-section complex-form-section">
          <div className="customer-form-section__heading">
            <span aria-hidden="true">01</span>
            <div>
              <h2>Основные сведения</h2>
              <p>Название, застройщик, класс и описание проекта.</p>
            </div>
          </div>
          <div className="field-grid customer-form-grid">
            <label className="form-field" htmlFor="complex-name">
              Название ЖК *
              <input
                id="complex-name"
                value={formState.name}
                maxLength={255}
                aria-invalid={Boolean(fieldErrors.name)}
                aria-describedby={fieldErrors.name ? 'complex-name-error' : undefined}
                onChange={(event) => updateField('name', event.target.value)}
              />
              <FieldError id="complex-name-error" message={fieldErrors.name} />
            </label>
            <RemoteSelect searchable
              dictionary="developers" label={"Застройщик"}
              value={formState.developerId} onChange={(value) => updateField('developerId', value)}
              initialOptions={(options.developers ?? []).map((option) => ({ id: option.id, label: option.label }))}
              truncated={options.truncated.developers}
              error={fieldErrors.developerId}
              required
            />
            <RemoteSelect searchable
              dictionary="real-estate-classes" label={"Класс ЖК"}
              value={formState.realEstateClassId} onChange={(value) => updateField('realEstateClassId', value)}
              initialOptions={(options.realEstateClasses ?? []).map((option) => ({ id: option.id, label: option.name }))}
              truncated={options.truncated.realEstateClasses}
              error={fieldErrors.realEstateClassId}
              required
            />
            <RemoteSelect searchable
              dictionary="real-estate-types" label={"Тип недвижимости"}
              value={formState.realEstateTypeId} onChange={(value) => updateField('realEstateTypeId', value)}
              initialOptions={(options.realEstateTypes ?? []).map((option) => ({ id: option.id, label: option.name }))}
              truncated={options.truncated.realEstateTypes}
              error={fieldErrors.realEstateTypeId}
              required
            />
            <label className="form-field form-field--wide" htmlFor="complex-description">
              Описание
              <textarea
                id="complex-description"
                value={formState.description}
                onChange={(event) => updateField('description', event.target.value)}
              />
            </label>
            <label className="form-field form-field--wide" htmlFor="complex-investment">
              Инвестиционный потенциал
              <textarea
                id="complex-investment"
                value={formState.investmentPotential}
                onChange={(event) => updateField('investmentPotential', event.target.value)}
              />
            </label>
            <label className="developer-active-field form-field--wide">
              <input
                type="checkbox"
                checked={formState.isActive}
                onChange={(event) => updateField('isActive', event.target.checked)}
              />
              <span>
                ЖК активен
                <small>Неактивные записи остаются в справочнике.</small>
              </span>
            </label>
          </div>
        </section>

        <section className="customer-form-section complex-form-section">
          <div className="customer-form-section__heading">
            <span aria-hidden="true">02</span>
            <div><h2>Локация и материалы</h2><p>Адресная и презентационная информация.</p></div>
          </div>
          <div className="field-grid customer-form-grid">
            <RemoteSelect dictionary="locations" label="Регион"
              filters={{ category: 'region' }} value={formState.regionLocationId}
              error={fieldErrors.regionLocationId}
              onChange={(value) => {
                setLocationChanged(true)
                setFormState((current) => ({ ...current, regionLocationId: value, districtLocationId: '', locationId: '' }))
                setFieldErrors((current) => ({ ...current, regionLocationId: '', districtLocationId: '', locationId: '' }))
              }} />
            <RemoteSelect dictionary="locations" label="Административный район"
              filters={{ category: 'district', regionId: formState.regionLocationId || undefined }}
              value={formState.districtLocationId} error={fieldErrors.districtLocationId}
              onChange={(value, option) => {
                setLocationChanged(true)
                setFormState((current) => ({ ...current, districtLocationId: value, locationId: '',
                  regionLocationId: option?.regionId ? String(option.regionId) : current.regionLocationId }))
                setFieldErrors((current) => ({ ...current, regionLocationId: '', districtLocationId: '', locationId: '' }))
              }} />
            <RemoteSelect dictionary="locations" label="Населённый пункт"
              filters={{ category: 'locality', regionId: formState.regionLocationId || undefined,
                relatedToId: formState.districtLocationId || undefined, activeOnly: 'true', includeContext: 'true' }}
              value={formState.locationId} onChange={(value, option) => {
                setLocationChanged(true)
                setFormState((current) => ({ ...current, locationId: value,
                  regionLocationId: option?.regionLocationId ? String(option.regionLocationId) : current.regionLocationId,
                  districtLocationId: option && value ? String(option.districtLocationId ?? '') : current.districtLocationId }))
                setFieldErrors((current) => ({ ...current, regionLocationId: '', districtLocationId: '', locationId: '' }))
              }}
              error={fieldErrors.locationId} required={!canPreserveLocation || Boolean(formState.locationId)} />
            {canPreserveLocation && !formState.locationId ? <p className="field-hint">
              Населённый пункт пока не уточнён. Можно сохранить остальные изменения, сохранив текущую территорию ЖК.
            </p> : null}
            <label className="form-field" htmlFor="complex-map-link">
              Ссылка на карте
              <input
                id="complex-map-link"
                type="url"
                value={formState.mapLink}
                placeholder="https://"
                onChange={(event) => updateField('mapLink', event.target.value)}
              />
            </label>
            <label className="form-field" htmlFor="complex-presentation-link">
              Ссылка на презентацию
              <input
                id="complex-presentation-link"
                type="url"
                value={formState.presentationLink}
                placeholder="https://"
                onChange={(event) => updateField('presentationLink', event.target.value)}
              />
            </label>
            <ComplexPhotoEditor complex={complexQuery.data} files={photos}
              removedPhotoKeys={removedPhotoKeys} onRemovalChange={(keys) => {
                setRemovedPhotoKeys(keys)
                setFieldErrors((current) => ({ ...current, removedPhotoIds: '', primaryPhotoId: '', photos: '' }))
              }}
              primarySelection={primarySelection} onPrimaryChange={setPrimarySelection}
              disabled={mutation.isPending}
              error={fieldErrors.photos || fieldErrors.removedPhotoIds || fieldErrors.primaryPhotoId || fieldErrors.primaryPhotoIndex || fieldErrors.photo}
              onFilesChange={(files) => {
                setPhotos(files)
                setFieldErrors((current) => ({ ...current, photos: '', primaryPhotoId: '', primaryPhotoIndex: '' }))
              }} />
          </div>
        </section>

        <RealEstateComplexBuildingEditor
          rows={buildingRows}
          quarters={options.quarters}
          error={fieldErrors.buildings}
          onAdd={() => setBuildingRows((current) => [
            ...current,
            createEmptyBuildingRow(),
          ])}
          onChange={(index, row) => setBuildingRows((current) => (
            current.map((item, itemIndex) => itemIndex === index ? row : item)
          ))}
          onRemove={(index) => setBuildingRows((current) => (
            current.filter((_item, itemIndex) => itemIndex !== index)
          ))}
        />
        <RealEstateComplexMetroEditor
          hasLocation={Boolean(formState.locationId) || canPreserveLocation}
          rows={metroRows}
          options={options}
          error={fieldErrors.metroAvailability}
          onAdd={() => setMetroRows((current) => [
            ...current,
            createEmptyMetroRow(),
          ])}
          onChange={(index, row) => setMetroRows((current) => (
            current.map((item, itemIndex) => itemIndex === index ? row : item)
          ))}
          onRemove={(index) => setMetroRows((current) => (
            current.filter((_item, itemIndex) => itemIndex !== index)
          ))}
        />

        {optionsTruncated ? (
          <Notice tone="info" className="filter-panel__notice">
            Введите текст в поле выбора для поиска по справочнику. Остальные варианты подгружаются при прокрутке списка.
          </Notice>
        ) : null}
        {fieldErrors.form ? (
          <Notice as="p" tone="error" role="alert" className="form-error">{fieldErrors.form}</Notice>
        ) : null}
        <div className="customer-form-actions">
          <button
            className="button button--primary"
            type="submit"
            disabled={mutation.isPending}
          >
            {mutation.isPending
              ? 'Сохраняем…'
              : isEditing ? 'Сохранить изменения' : 'Создать ЖК'}
          </button>
          <Link className="button button--secondary" to="/property/complexes">
            Отмена
          </Link>
        </div>
      </form>
    </div>
  )
}
