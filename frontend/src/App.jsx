import { Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { useAuth } from './auth/AuthContext'
import { AppLayout, PublicLayout } from './components/Layout'
import { Spinner } from './components/ui'
import Landing from './pages/Landing'
import { Login, Register, VerifyEmail, ForgotPassword, ResetPassword } from './pages/AuthPages'
import Dashboard from './pages/Dashboard'
import Profile from './pages/Profile'
import NotFound from './pages/NotFound'
import ComingSoon from './pages/ComingSoon'
import LawsHome from './pages/laws/LawsHome'
import ActPage from './pages/laws/ActPage'
import SectionPage from './pages/laws/SectionPage'
import Bookmarks from './pages/laws/Bookmarks'
import DocumentsHome from './pages/documents/DocumentsHome'
import Wizard from './pages/documents/Wizard'
import DocumentView from './pages/documents/DocumentView'
import LawyerDirectory from './pages/lawyers/LawyerDirectory'
import LawyerDetail from './pages/lawyers/LawyerDetail'
import Appointments from './pages/lawyers/Appointments'
import Availability from './pages/lawyers/Availability'
import LawyerProfile from './pages/lawyers/LawyerProfile'
import CasesHome from './pages/cases/CasesHome'
import CaseDetail from './pages/cases/CaseDetail'
import ComplaintsHome from './pages/complaints/ComplaintsHome'
import ComplaintWizard from './pages/complaints/ComplaintWizard'
import ComplaintView from './pages/complaints/ComplaintView'
import JudgmentsHome from './pages/judgments/JudgmentsHome'
import JudgmentView from './pages/judgments/JudgmentView'
import RightsHome from './pages/rights/RightsHome'
import GuidePage from './pages/rights/GuidePage'
import Analytics from './pages/admin/Analytics'
import AdminLawyers from './pages/admin/Lawyers'
import AdminUsers from './pages/admin/Users'
import AdminAudit from './pages/admin/Audit'
import AdminLaws from './pages/admin/Laws'
import AdminAnswers from './pages/admin/Answers'
import AdminJudgments from './pages/admin/Judgments'
import Chat from './pages/chat/Chat'
import Notifications from './pages/lawyers/Notifications'

function RequireAuth({ roles }) {
  const { user, ready } = useAuth()
  const location = useLocation()
  if (!ready) return <Spinner label="Restoring your session" />
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />
  if (roles && !roles.includes(user.role)) return <Navigate to="/app" replace />
  return <Outlet />
}

function GuestOnly() {
  const { user, ready } = useAuth()
  if (!ready) return <Spinner />
  return user ? <Navigate to="/app" replace /> : <Outlet />
}

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<Landing />} />
        <Route element={<GuestOnly />}>
          <Route path="login" element={<Login />} />
          <Route path="register" element={<Register />} />
          <Route path="forgot-password" element={<ForgotPassword />} />
        </Route>
        <Route path="laws" element={<LawsHome base="/laws" bare />} />
        <Route path="laws/sections/:sectionId" element={<SectionPage base="/laws" bare />} />
        <Route path="laws/:actId" element={<ActPage base="/laws" bare />} />
        <Route path="verify-email" element={<VerifyEmail />} />
        <Route path="reset-password" element={<ResetPassword />} />
      </Route>

      <Route path="app" element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="profile" element={<Profile />} />
          <Route path="laws" element={<LawsHome base="/app/laws" />} />
          <Route path="laws/sections/:sectionId" element={<SectionPage base="/app/laws" />} />
          <Route path="laws/:actId" element={<ActPage base="/app/laws" />} />
          <Route path="saved" element={<Bookmarks />} />
          <Route path="documents" element={<DocumentsHome />} />
          <Route path="documents/new/:kind" element={<Wizard />} />
          <Route path="documents/:docId" element={<DocumentView />} />
          <Route element={<RequireAuth roles={['citizen', 'admin']} />}>
            <Route path="lawyers" element={<LawyerDirectory />} />
            <Route path="lawyers/:lawyerId" element={<LawyerDetail />} />
          </Route>
          <Route path="cases" element={<CasesHome />} />
          <Route path="cases/:caseId" element={<CaseDetail />} />
          <Route path="complaints" element={<ComplaintsHome />} />
          <Route path="complaints/new" element={<ComplaintWizard />} />
          <Route path="complaints/:id" element={<ComplaintView />} />
          <Route path="judgments" element={<JudgmentsHome />} />
          <Route path="judgments/:id" element={<JudgmentView />} />
          <Route path="rights" element={<RightsHome />} />
          <Route path="rights/guides/:slug" element={<GuidePage />} />
          <Route path="ask" element={<Chat />} />
          <Route path="ask/:chatId" element={<Chat />} />
          <Route path="appointments" element={<Appointments />} />
          <Route path="notifications" element={<Notifications />} />
          <Route element={<RequireAuth roles={['lawyer']} />}>
            <Route path="availability" element={<Availability />} />
            <Route path="lawyer-profile" element={<LawyerProfile />} />
          </Route>
          <Route element={<RequireAuth roles={['admin']} />}>
            <Route path="admin/analytics" element={<Analytics />} />
            <Route path="admin/lawyers" element={<AdminLawyers />} />
            <Route path="admin/users" element={<AdminUsers />} />
            <Route path="admin/audit" element={<AdminAudit />} />
            <Route path="admin/laws" element={<AdminLaws />} />
            <Route path="admin/answers" element={<AdminAnswers />} />
            <Route path="admin/judgments" element={<AdminJudgments />} />
          </Route>
          <Route path="*" element={<ComingSoon />} />
        </Route>
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}
