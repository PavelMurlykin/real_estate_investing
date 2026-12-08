import { lazy } from 'react'
import { Route, Routes } from 'react-router-dom'

import { AppShell } from './AppShell'

const HomePage = lazy(async () => ({
  default: (await import('@/pages/HomePage')).HomePage,
}))
const LoginPage = lazy(async () => ({
  default: (await import('@/pages/LoginPage')).LoginPage,
}))
const RegistrationPage = lazy(async () => ({
  default: (await import('@/pages/RegistrationPage')).RegistrationPage,
}))
const ProfilePage = lazy(async () => ({
  default: (await import('@/pages/ProfilePage')).ProfilePage,
}))
const PasswordChangePage = lazy(async () => ({
  default: (await import('@/pages/PasswordChangePage')).PasswordChangePage,
}))
const PasswordResetRequestPage = lazy(async () => ({
  default: (
    await import('@/pages/PasswordResetRequestPage')
  ).PasswordResetRequestPage,
}))
const PasswordResetTokenPage = lazy(async () => ({
  default: (
    await import('@/pages/PasswordResetTokenPage')
  ).PasswordResetTokenPage,
}))
const PasswordResetConfirmPage = lazy(async () => ({
  default: (
    await import('@/pages/PasswordResetConfirmPage')
  ).PasswordResetConfirmPage,
}))
const PropertyListPage = lazy(async () => ({
  default: (await import('@/pages/PropertyListPage')).PropertyListPage,
}))
const PropertyDetailPage = lazy(async () => ({
  default: (await import('@/pages/PropertyDetailPage')).PropertyDetailPage,
}))
const PropertyFormPage = lazy(async () => ({
  default: (await import('@/pages/PropertyFormPage')).PropertyFormPage,
}))
const CompanyGroupListPage = lazy(async () => ({
  default: (await import('@/pages/CompanyGroupListPage')).CompanyGroupListPage,
}))
const CompanyGroupFormPage = lazy(async () => ({
  default: (await import('@/pages/CompanyGroupFormPage')).CompanyGroupFormPage,
}))
const DeveloperListPage = lazy(async () => ({
  default: (await import('@/pages/DeveloperListPage')).DeveloperListPage,
}))
const DeveloperFormPage = lazy(async () => ({
  default: (await import('@/pages/DeveloperFormPage')).DeveloperFormPage,
}))
const RealEstateComplexListPage = lazy(async () => ({
  default: (await import('@/pages/RealEstateComplexListPage'))
    .RealEstateComplexListPage,
}))
const RealEstateComplexDetailPage = lazy(async () => ({
  default: (await import('@/pages/RealEstateComplexDetailPage'))
    .RealEstateComplexDetailPage,
}))
const RealEstateComplexFormPage = lazy(async () => ({
  default: (await import('@/pages/RealEstateComplexFormPage'))
    .RealEstateComplexFormPage,
}))
const PropertyDictionaryPage = lazy(async () => ({
  default: (await import('@/pages/PropertyDictionaryPage'))
    .PropertyDictionaryPage,
}))
const GeographyPage = lazy(async () => ({ default: (await import('@/pages/GeographyPage')).GeographyPage }))
const LocationDictionaryPage = lazy(async () => ({
  default: (await import('@/pages/LocationDictionaryPage'))
    .LocationDictionaryPage,
}))
const BankListPage = lazy(async () => ({
  default: (await import('@/pages/BankListPage')).BankListPage,
}))
const BankDetailPage = lazy(async () => ({
  default: (await import('@/pages/BankDetailPage')).BankDetailPage,
}))
const BankFormPage = lazy(async () => ({
  default: (await import('@/pages/BankFormPage')).BankFormPage,
}))
const MortgageProgramListPage = lazy(async () => ({
  default: (await import('@/pages/MortgageProgramListPage'))
    .MortgageProgramListPage,
}))
const MortgageProgramDetailPage = lazy(async () => ({
  default: (await import('@/pages/MortgageProgramDetailPage'))
    .MortgageProgramDetailPage,
}))
const MortgageProgramFormPage = lazy(async () => ({
  default: (await import('@/pages/MortgageProgramFormPage'))
    .MortgageProgramFormPage,
}))
const DeveloperMortgageProgramListPage = lazy(async () => ({
  default: (await import('@/pages/DeveloperMortgageProgramListPage'))
    .DeveloperMortgageProgramListPage,
}))
const DeveloperMortgageProgramDetailPage = lazy(async () => ({
  default: (await import('@/pages/DeveloperMortgageProgramDetailPage'))
    .DeveloperMortgageProgramDetailPage,
}))
const DeveloperMortgageProgramFormPage = lazy(async () => ({
  default: (await import('@/pages/DeveloperMortgageProgramFormPage'))
    .DeveloperMortgageProgramFormPage,
}))
const KeyRatePage = lazy(async () => ({
  default: (await import('@/pages/KeyRatePage')).KeyRatePage,
}))
const CustomerListPage = lazy(async () => ({
  default: (await import('@/pages/CustomerListPage')).CustomerListPage,
}))
const CustomerDetailPage = lazy(async () => ({
  default: (await import('@/pages/CustomerDetailPage')).CustomerDetailPage,
}))
const CustomerFormPage = lazy(async () => ({
  default: (await import('@/pages/CustomerFormPage')).CustomerFormPage,
}))
const MortgageCalculatorPage = lazy(async () => ({
  default: (await import('@/pages/MortgageCalculatorPage'))
    .MortgageCalculatorPage,
}))
const TrenchMortgageCalculatorPage = lazy(async () => ({
  default: (await import('@/pages/TrenchMortgageCalculatorPage'))
    .TrenchMortgageCalculatorPage,
}))
const SavedMortgageCalculationListPage = lazy(async () => ({
  default: (await import('@/pages/SavedMortgageCalculationListPage'))
    .SavedMortgageCalculationListPage,
}))
const SavedMortgageCalculationDetailPage = lazy(async () => ({
  default: (await import('@/pages/SavedMortgageCalculationDetailPage'))
    .SavedMortgageCalculationDetailPage,
}))
const SavedTrenchMortgageCalculationListPage = lazy(async () => ({
  default: (
    await import('@/pages/SavedTrenchMortgageCalculationListPage')
  ).SavedTrenchMortgageCalculationListPage,
}))
const SavedTrenchMortgageCalculationDetailPage = lazy(async () => ({
  default: (
    await import('@/pages/SavedTrenchMortgageCalculationDetailPage')
  ).SavedTrenchMortgageCalculationDetailPage,
}))
const NotFoundPage = lazy(async () => ({
  default: (await import('@/pages/NotFoundPage')).NotFoundPage,
}))

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<HomePage />} />
        <Route path="users/login" element={<LoginPage />} />
        <Route path="users/register" element={<RegistrationPage />} />
        <Route path="users/profile/edit" element={<ProfilePage />} />
        <Route path="users/password/change" element={<PasswordChangePage />} />
        <Route
          path="users/password/reset"
          element={<PasswordResetRequestPage />}
        />
        <Route
          path="users/password/reset/:userIdentifier/:token"
          element={<PasswordResetTokenPage />}
        />
        <Route
          path="users/password/reset/confirm"
          element={<PasswordResetConfirmPage />}
        />
        <Route path="property" element={<PropertyListPage />} />
        <Route path="property/create" element={<PropertyFormPage />} />
        <Route
          path="property/:propertyId"
          element={<PropertyDetailPage />}
        />
        <Route
          path="property/:propertyId/update"
          element={<PropertyFormPage />}
        />
        <Route path="property/company-groups" element={<CompanyGroupListPage />} />
        <Route
          path="property/company-groups/create"
          element={<CompanyGroupFormPage />}
        />
        <Route
          path="property/company-groups/:companyGroupId/update"
          element={<CompanyGroupFormPage />}
        />
        <Route path="property/developers" element={<DeveloperListPage />} />
        <Route path="property/developers/create" element={<DeveloperFormPage />} />
        <Route
          path="property/developers/:developerId/update"
          element={<DeveloperFormPage />}
        />
        <Route path="property/complexes" element={<RealEstateComplexListPage />} />
        <Route
          path="property/complexes/create"
          element={<RealEstateComplexFormPage />}
        />
        <Route
          path="property/complexes/:complexId"
          element={<RealEstateComplexDetailPage />}
        />
        <Route
          path="property/complexes/:complexId/update"
          element={<RealEstateComplexFormPage />}
        />
        <Route path="property/dictionaries" element={<PropertyDictionaryPage />} />
        <Route
          path="property/dictionaries/:dictionaryKey"
          element={<PropertyDictionaryPage />}
        />
        <Route
          path="property/dictionaries/:dictionaryKey/:entryId/edit"
          element={<PropertyDictionaryPage />}
        />
        <Route path="locations" element={<LocationDictionaryPage />} />
        <Route path="locations/localities" element={<GeographyPage />} />
        <Route
          path="locations/:dictionaryKey"
          element={<LocationDictionaryPage />}
        />
        <Route
          path="locations/:dictionaryKey/:entryId/edit"
          element={<LocationDictionaryPage />}
        />
        <Route path="bank" element={<BankListPage />} />
        <Route path="bank/banks/create" element={<BankFormPage />} />
        <Route path="bank/banks/:bankId" element={<BankDetailPage />} />
        <Route path="bank/banks/:bankId/edit" element={<BankFormPage />} />
        <Route
          path="bank/mortgage-programs"
          element={<MortgageProgramListPage />}
        />
        <Route
          path="bank/mortgage-programs/new"
          element={<MortgageProgramFormPage />}
        />
        <Route
          path="bank/mortgage-programs/:mortgageProgramId"
          element={<MortgageProgramDetailPage />}
        />
        <Route
          path="bank/mortgage-programs/:mortgageProgramId/edit"
          element={<MortgageProgramFormPage />}
        />
        <Route
          path="bank/developer-programs"
          element={<DeveloperMortgageProgramListPage />}
        />
        <Route
          path="bank/developer-programs/create"
          element={<DeveloperMortgageProgramFormPage />}
        />
        <Route
          path="bank/developer-programs/:developerProgramId"
          element={<DeveloperMortgageProgramDetailPage />}
        />
        <Route
          path="bank/developer-programs/:developerProgramId/edit"
          element={<DeveloperMortgageProgramFormPage />}
        />
        <Route path="bank/key-rate" element={<KeyRatePage />} />
        <Route path="customers" element={<CustomerListPage />} />
        <Route path="customers/create" element={<CustomerFormPage />} />
        <Route
          path="customers/:customerId"
          element={<CustomerDetailPage />}
        />
        <Route
          path="customers/:customerId/update"
          element={<CustomerFormPage />}
        />
        <Route path="mortgage" element={<MortgageCalculatorPage />} />
        <Route
          path="mortgage/trench"
          element={<TrenchMortgageCalculatorPage />}
        />
        <Route
          path="mortgage/calculations"
          element={<SavedMortgageCalculationListPage />}
        />
        <Route
          path="mortgage/calculations/:calculationId"
          element={<SavedMortgageCalculationDetailPage />}
        />
        <Route
          path="mortgage/trench-calculations"
          element={<SavedTrenchMortgageCalculationListPage />}
        />
        <Route
          path="mortgage/trench-calculations/:calculationId"
          element={<SavedTrenchMortgageCalculationDetailPage />}
        />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
