import { LocationFilters } from '@/features/locations/LocationFilters'
import { useTableSearchParams } from '@/shared/lib/useTableSearchParams'
import { LiveFilterInput } from '@/shared/ui/LiveFilterInput'
import { RemoteSelect } from '@/shared/ui/RemoteSelect'

const propertyRanges = [
  ['area', 'Площадь, м²', 99999999.99],
  ['propertyCost', 'Стоимость, ₽', 9999999999999.99],
] as const

export function PropertyFilters() {
  const [parameters, updateParameters] = useTableSearchParams()
  const update = (name: string, value: string, dependents: string[] = []) => {
    updateParameters((next) => {
      if (value && value !== next.get(name)) dependents.forEach((field) => next.delete(field))
      if (value) next.set(name, value)
      else next.delete(name)
      next.delete('page')
    })
  }
  const select = (dictionary: string, label: string, name: string, dependents: string[] = [], filters = {}) => (
    <RemoteSelect filter dictionary={dictionary} label={label} value={parameters.get(name) ?? ''}
      initialOptions={[]} truncated filters={filters} onChange={(value) => update(name, value, dependents)} />
  )
  return (
    <div className="field-grid table-filters">
      <LiveFilterInput label="Поиск" parameter="search" placeholder="Локация, ЖК, корпус или квартира" />
      <LocationFilters />
      {select('developers', 'Застройщик', 'developer', ['realEstateComplex', 'building'])}
      {select('complexes', 'Жилой комплекс', 'realEstateComplex', ['building'], {
        regionLocationId: parameters.get('regionLocationId'), districtLocationId: parameters.get('districtLocationId'), localityId: parameters.get('localityId'), developerId: parameters.get('developer'),
      })}
      {select('buildings', 'Корпус', 'building', [], { realEstateComplexId: parameters.get('realEstateComplex'), regionLocationId: parameters.get('regionLocationId'), districtLocationId: parameters.get('districtLocationId'), localityId: parameters.get('localityId') })}
      {select('layouts', 'Планировка', 'layout')}
      <LiveFilterInput label="Номер квартиры" parameter="apartmentNumber" />
      {propertyRanges.map(([name, label, maximum]) => (
        <fieldset className="filter-range" key={name}>
          <legend>{label}</legend>
          <LiveFilterInput label={`${label}: от`} caption="От" parameter={`${name}From`} type="number" max={maximum} />
          <LiveFilterInput label={`${label}: до`} caption="До" parameter={`${name}To`} type="number" max={maximum} />
        </fieldset>
      ))}
    </div>
  )
}
