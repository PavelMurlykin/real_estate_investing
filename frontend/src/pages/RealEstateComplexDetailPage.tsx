import { Notice } from '@/shared/ui/Notice'
import { ComplexLocationsPanel } from '@/features/locations/ComplexLocationsPanel'
import { restoreFocus } from '@/shared/lib/restoreFocus'
import { ModalDialog } from '@/shared/ui/ModalDialog'
import { ComplexPhotos } from '@/features/realEstateComplex/ComplexPhotos'
import { MetroLineStripe, TransportIcon } from '@/features/realEstateComplex/MetroAccess'
import { InteractiveTable } from '@/shared/ui/InteractiveTable'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { ApiError } from '@/api/client'
import {
  deleteRealEstateComplex,
  realEstateComplexDetailQueryOptions,
  sessionQueryOptions,
} from '@/api/queries'
import { formatDate, formatDateTime, formatInteger } from '@/shared/lib/formatters'
import { useDocumentTitle } from '@/shared/lib/useDocumentTitle'
import { EmptyState, ErrorState, PageLoadingState } from '@/shared/ui/AsyncState'

function formatBuildingPeriod(value: string | null) {
  if (!value) return '—'
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return formatDate(value)
  return value
}

export function RealEstateComplexDetailPage() {
  const { complexId = '' } = useParams()
  const complexIdentifier = Number(complexId)
  const hasValidIdentifier = Number.isInteger(complexIdentifier)
    && complexIdentifier > 0
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const complexQuery = useQuery({
    ...realEstateComplexDetailQueryOptions(complexIdentifier),
    enabled: hasValidIdentifier,
  })
  const sessionQuery = useQuery(sessionQueryOptions)
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false)
  const deleteTriggerRef = useRef<HTMLButtonElement>(null)
  const deleteTitleRef = useRef<HTMLHeadingElement>(null)
  const deleteCancelButtonRef = useRef<HTMLButtonElement>(null)
  const deleteConfirmButtonRef = useRef<HTMLButtonElement>(null)
  const deleteMutation = useMutation({
    mutationFn: () => deleteRealEstateComplex(complexIdentifier),
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ['real-estate-complexes'],
      })
      await queryClient.invalidateQueries({ queryKey: ['overview'] })
      queryClient.removeQueries({
        queryKey: ['real-estate-complex', complexIdentifier],
      })
      navigate('/property/complexes')
    },
  })
  useDocumentTitle(complexQuery.data?.name ?? 'Карточка жилого комплекса')

  const closeDeleteDialog = () => {
    if (deleteMutation.isPending) return
    setIsDeleteDialogOpen(false)
    restoreFocus(deleteTriggerRef.current)
  }

  if (!hasValidIdentifier) {
    return (
      <EmptyState
        title="Жилой комплекс не найден"
        description="Проверьте адрес или вернитесь к списку жилых комплексов."
        action={(
          <Link className="button button--secondary" to="/property/complexes">
            К списку
          </Link>
        )}
      />
    )
  }
  if (complexQuery.isLoading) return <PageLoadingState />
  if (complexQuery.isError || !complexQuery.data) {
    return (
      <ErrorState
        title="Жилой комплекс не найден или недоступен"
        onRetry={() => complexQuery.refetch()}
      />
    )
  }

  const realEstateComplex = complexQuery.data
  const canManageCatalogs = (
    sessionQuery.data?.capabilities.manageCatalogs === true
  )

  return (
    <div className="page-stack complex-detail-page detail-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Карточка жилого комплекса</span>
          <h1>{realEstateComplex.name}</h1>
          <p>
            {realEstateComplex.location?.label ?? [realEstateComplex.city, realEstateComplex.district].filter(Boolean).join(', ')} ·{' '}
            {realEstateComplex.developer.label}
          </p>
        </div>
        <div className="page-header__actions">
          <Link className="button button--secondary" to="/property/complexes">
            К списку
          </Link>
          {canManageCatalogs ? (
            <>
              <Link
                className="button button--secondary"
                to={`/property/complexes/${realEstateComplex.id}/update`}
              >
                Редактировать
              </Link>
              <button
                className="button button--danger"
                type="button"
                ref={deleteTriggerRef}
                onClick={() => {
                  deleteMutation.reset()
                  setIsDeleteDialogOpen(true)
                }}
              >
                Удалить
              </button>
            </>
          ) : null}
        </div>
      </header>

      <section className="complex-hero-card detail-card">
        <ComplexPhotos key={realEstateComplex.id} complex={realEstateComplex} />
        <div className="complex-summary">
          <div className="property-highlight-card__tags">
            <span>{realEstateComplex.realEstateClass}</span>
            <span>{realEstateComplex.realEstateType}</span>
            <span>{realEstateComplex.isActive ? 'Активен' : 'Неактивен'}</span>
          </div>
          <dl className="property-detail-facts">
            <div><dt>Застройщик</dt><dd>{realEstateComplex.developer.label}</dd></div>
            <div><dt>Регион</dt><dd>{realEstateComplex.region}</dd></div>
            <div><dt>Город</dt><dd>{realEstateComplex.city}</dd></div>
            <div><dt>Район</dt><dd>{realEstateComplex.district}</dd></div>
            <div>
              <dt>Корпусов</dt>
              <dd>{formatInteger(realEstateComplex.buildings.length)}</dd>
            </div>
            <div>
              <dt>Доступность метро</dt>
              <dd className="complex-metro-summary">
                {realEstateComplex.metroAvailability.filter((row) => row.isActive).map((row) => (
                  <span key={row.id}>
                    <TransportIcon mode={row.transportAccessibilityType} />
                    <span className="complex-metro-station">
                      <MetroLineStripe line={row.line} color={row.lineColor} />
                      <span>{row.station} · {row.walkingTimeMinutes} мин.</span>
                    </span>
                  </span>
                ))}
                {realEstateComplex.metroAvailability.length === 0 ? 'Не заполнена' : null}
              </dd>
            </div>
          </dl>
          {realEstateComplex.mapUrl || realEstateComplex.presentationUrl ? (
            <div className="property-resource-links">
              {realEstateComplex.mapUrl ? (
                <a href={realEstateComplex.mapUrl} target="_blank" rel="noreferrer">
                  Открыть на карте <span aria-hidden="true">↗</span>
                </a>
              ) : null}
              {realEstateComplex.presentationUrl ? (
                <a
                  href={realEstateComplex.presentationUrl}
                  target="_blank"
                  rel="noreferrer"
                >
                  Открыть презентацию <span aria-hidden="true">↗</span>
                </a>
              ) : null}
            </div>
          ) : null}
        </div>
      </section>

      <div className="complex-description-grid">
        <section className="saved-property-card detail-card">
          <div className="section-heading">
            <div><span className="eyebrow">О проекте</span><h2>Описание</h2></div>
          </div>
          {realEstateComplex.description ? <p className="complex-copy">{realEstateComplex.description}</p>
            : <EmptyState compact title="Описание не заполнено." />}
        </section>
        <section className="saved-property-card detail-card">
          <div className="section-heading">
            <div><span className="eyebrow">Инвестиции</span><h2>Потенциал</h2></div>
          </div>
          {realEstateComplex.investmentPotential ? <p className="complex-copy">{realEstateComplex.investmentPotential}</p>
            : <EmptyState compact title="Инвестиционный потенциал не заполнен." />}
        </section>
      </div>

      <ComplexLocationsPanel complexId={realEstateComplex.id} canManage={canManageCatalogs} />
      <section className="saved-property-card detail-card" aria-labelledby="complex-buildings-title">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Состав проекта</span>
            <h2 id="complex-buildings-title">Корпуса</h2>
          </div>
        </div>
        {realEstateComplex.buildings.length ? (
          <div className="property-table-wrapper">
            <InteractiveTable rows={realEstateComplex.buildings} getRowKey={(building) => building.id}
              caption={`Корпуса жилого комплекса`} className="property-table complex-related-table"
              columns={[
                { id: 'column0', label: "Корпус", value: (building) => building.number, render: (building) => <><strong>{building.number}</strong></> },
                { id: 'column1', label: "Адрес", value: (building) => building.address, render: (building) => <>{building.address || '—'}</> },
                { id: 'column2', label: "Ввод", value: (building) => building.commissioningDate ?? (building.commissioningYear ? `${building.commissioningYear}-${(building.commissioningQuarter ?? 1) * 3}-01` : null), searchValue: (building) => formatBuildingPeriod(building.commissioning), render: (building) => <>{formatBuildingPeriod(building.commissioning)}</> },
                { id: 'column3', label: "Ключи", value: (building) => building.keyHandoverDate ?? (building.keyHandoverYear ? `${building.keyHandoverYear}-${(building.keyHandoverQuarter ?? 1) * 3}-01` : null), searchValue: (building) => formatBuildingPeriod(building.keyHandover), render: (building) => <>{formatBuildingPeriod(building.keyHandover)}</> },
                { id: 'column4', label: "Объектов", value: (building) => building.propertyCount, render: (building) => <>{formatInteger(building.propertyCount)}</> },
              ]} />
          </div>
        ) : <EmptyState compact title="Корпуса не добавлены." />}
      </section>

      <section className="saved-property-card detail-card" aria-labelledby="complex-metro-title">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Транспорт</span>
            <h2 id="complex-metro-title">Доступность метро</h2>
          </div>
        </div>
        {realEstateComplex.metroAvailability.length ? (
          <div className="property-table-wrapper">
            <InteractiveTable rows={realEstateComplex.metroAvailability} getRowKey={(availability) => availability.id}
              caption={`Метро рядом с жилым комплексом`} className="property-table complex-related-table complex-metro-table"
              columns={[
                { id: 'column0', label: 'Станция', value: (availability) => availability.station,
                  searchValue: (availability) => `${availability.station} ${availability.line}`,
                  render: (availability) => <span className="complex-metro-station">
                    <MetroLineStripe line={availability.line} color={availability.lineColor} />
                    <strong>{availability.station}</strong>
                  </span> },
                { id: 'column2', label: "Способ", value: (availability) => availability.transportAccessibilityType, render: (availability) => <TransportIcon mode={availability.transportAccessibilityType} /> },
                { id: 'column3', label: "Время", value: (availability) => availability.walkingTimeMinutes, render: (availability) => <>{availability.walkingTimeMinutes}мин.</> },
              ]} />
          </div>
        ) : <EmptyState compact title="Доступность метро не заполнена." />}
      </section>

      <section className="property-system-information" aria-label="Системная информация">
        <span>Создано: {formatDateTime(realEstateComplex.createdAt)}</span>
        <span>Обновлено: {formatDateTime(realEstateComplex.updatedAt)}</span>
      </section>

      {isDeleteDialogOpen ? (
        <ModalDialog labelledBy="complex-detail-delete-title" describedBy="complex-detail-delete-description" pending={deleteMutation.isPending} onClose={closeDeleteDialog}>
          <span className="eyebrow">Подтверждение</span>
          <h2 id="complex-detail-delete-title" ref={deleteTitleRef} tabIndex={-1}>
            Удалить жилой комплекс?
          </h2>
          <p id="complex-detail-delete-description">
            «{realEstateComplex.name}» будет удалён без возможности
            восстановления.
          </p>
          {deleteMutation.isError ? (
            <Notice as="p" tone="error" role="alert" className="form-error">
              {deleteMutation.error instanceof ApiError
                && deleteMutation.error.status === 409
                ? 'ЖК нельзя удалить, пока с его корпусами связаны объекты.'
                : 'Не удалось удалить жилой комплекс. Повторите попытку.'}
            </Notice>
          ) : null}
          <div className="confirmation-dialog__actions">
            <button
              className="button button--secondary"
              type="button"
              ref={deleteCancelButtonRef}
              disabled={deleteMutation.isPending}
              onClick={closeDeleteDialog}
            >
              Отмена
            </button>
            <button
              className="button button--danger"
              type="button"
              ref={deleteConfirmButtonRef}
              disabled={deleteMutation.isPending}
              onClick={() => {
                deleteTitleRef.current?.focus()
                deleteMutation.mutate()
              }}
            >
              {deleteMutation.isPending ? 'Удаляем…' : 'Удалить'}
            </button>
          </div>
        </ModalDialog>
      ) : null}
    </div>
  )
}
