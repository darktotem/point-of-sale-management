import { Navigate, Route, Routes } from 'react-router-dom'
import { EmptyState } from '@/components/ui/EmptyState'
import { AppShell } from '@/components/layout/AppShell'
import { AdminBranchesPage } from '@/features/admin/BranchesPage'
import { StaffPage } from '@/features/admin/StaffPage'
import { AccountPage } from '@/features/auth/AccountPage'
import { LoginPage } from '@/features/auth/LoginPage'
import { useAuth } from '@/features/auth/useAuth'
import { CheckoutPage } from '@/features/checkout/CheckoutPage'
import { ExpiryAlertsPage } from '@/features/expiry/ExpiryAlertsPage'
import { ProductsPage } from '@/features/products/ProductsPage'
import { DashboardPage } from '@/features/reports/DashboardPage'
import { SalesPage } from '@/features/sales/SalesPage'
import { MovementsPage } from '@/features/stock/MovementsPage'
import { BatchesPage } from '@/features/stock/BatchesPage'
import { StockInPage } from '@/features/stock/StockinPage'
import { StockPage } from '@/features/stock/StockPage'
import { VoidRequestsPage } from '@/features/voids/VoidRequestsPage'
import { ACCESS } from '@/lib/roles'
import { homePathFor } from '@/lib/navigation'
import { PATHS } from './paths'
import { ProtectedRoute } from './ProtectedRoute'

function HomeRedirect() {
  const { user } = useAuth()
  return <Navigate to={user ? homePathFor(user.role) : PATHS.login} replace />
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path={PATHS.login} element={<LoginPage />} />

      {/* Everything below needs a login */}
      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route index element={<HomeRedirect />} />
          <Route path={PATHS.account} element={<AccountPage />} />

          {/* ...and each group below needs one of the listed roles */}
          <Route element={<ProtectedRoute allow={ACCESS.checkout} />}>
            <Route path={PATHS.checkout} element={<CheckoutPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.sales} />}>
            <Route path={PATHS.sales} element={<SalesPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.voids} />}>
            <Route path={PATHS.voids} element={<VoidRequestsPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.reports} />}>
            <Route path={PATHS.reports} element={<DashboardPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.stock} />}>
            <Route path={PATHS.stock} element={<StockPage />} />
            <Route path={PATHS.batches} element={<BatchesPage />} />
            <Route path={PATHS.movements} element={<MovementsPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.stockIn} />}>
            <Route path={PATHS.stockIn} element={<StockInPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.expiry} />}>
            <Route path={PATHS.expiry} element={<ExpiryAlertsPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.products} />}>
            <Route path={PATHS.products} element={<ProductsPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.staff} />}>
            <Route path={PATHS.staff} element={<StaffPage />} />
          </Route>

          <Route element={<ProtectedRoute allow={ACCESS.branches} />}>
            <Route path={PATHS.branches} element={<AdminBranchesPage />} />
          </Route>

          <Route path="*" element={<EmptyState title="Page not found" message="That page doesn't exist." />} />
        </Route>
      </Route>
    </Routes>
  )
}
