import type { ReactNode } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'

import { AppShell } from './components/AppShell'
import { ArtifactEditorScreen } from './screens/ArtifactEditorScreen'
import { CoursesScreen } from './screens/CoursesScreen'
import { DashboardScreen } from './screens/DashboardScreen'
import { InboxScreen } from './screens/InboxScreen'
import { LoginScreen } from './screens/LoginScreen'
import { MaterialsScreen } from './screens/MaterialsScreen'
import { PlanReviewScreen } from './screens/PlanReviewScreen'
import { PlansScreen } from './screens/PlansScreen'
import { PublicationScreen } from './screens/PublicationScreen'
import { ReviewerScreen } from './screens/ReviewerScreen'
import { WizardScreen } from './screens/WizardScreen'
import { useSession } from './state/session'

function RequireSession({ children }: { children: ReactNode }) {
  const session = useSession()
  const location = useLocation()
  if (!session) return <Navigate to="/entrar" replace state={{ from: location.pathname }} />
  return <>{children}</>
}

export function AppRoutes() {
  const session = useSession()

  return (
    <Routes>
      <Route path="/entrar" element={session ? <Navigate to="/" replace /> : <LoginScreen />} />

      <Route
        element={
          <RequireSession>
            <AppShell />
          </RequireSession>
        }
      >
        <Route index element={<DashboardScreen />} />
        <Route path="generar" element={<WizardScreen />} />
        <Route path="planes" element={<PlansScreen />} />
        <Route path="planes/:planId" element={<PlanReviewScreen />} />
        <Route path="borradores" element={<InboxScreen />} />
        <Route path="borradores/:draftId" element={<ReviewerScreen />} />
        <Route path="borradores/:draftId/artefactos/:artifactId/editar" element={<ArtifactEditorScreen />} />
        <Route path="materiales" element={<MaterialsScreen />} />
        <Route path="publicacion" element={<PublicationScreen />} />
        <Route path="cursos" element={<CoursesScreen />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
