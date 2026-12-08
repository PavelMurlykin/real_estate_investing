import { SectionNavigation } from '@/shared/ui/SectionNavigation'

const items = [
  { to: '/bank', end: true, activePaths: ['/bank/banks/*'], label: 'Банки' },
  { to: '/bank/mortgage-programs', label: 'Ипотечные программы' },
  { to: '/bank/developer-programs', label: 'Программы застройщиков' },
  { to: '/bank/key-rate', label: 'Ключевая ставка' },
]

export function BankCatalogNavigation() {
  return <SectionNavigation label="Разделы банков" items={items} />
}
