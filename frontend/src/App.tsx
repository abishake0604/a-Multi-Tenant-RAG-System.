import { Navigate, Route, Routes } from 'react-router-dom'
import { Empty } from './components/UI'
import DashboardLayout from './layouts/DashboardLayout'
import ProtectedRoute from './routes/ProtectedRoute'
import { upcoming } from './routes/navigation'
import Login from './pages/Login'
import Overview from './pages/Overview'
import Companies from './pages/Companies'
import CompanyDetails from './pages/CompanyDetails'
import Documents from './pages/Documents'
import DocumentDetails from './pages/DocumentDetails'
import Chatbot from './pages/Chatbot'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path="/dashboard" element={<Overview />} />
          <Route path="/companies" element={<Companies />} />
          <Route path="/companies/:companyId" element={<CompanyDetails />} />
          <Route path="/documents/:companyId?" element={<Documents />} />
          <Route path="/documents/:companyId/:documentId" element={<DocumentDetails />} />
          <Route path="/chatbot/:companyId?" element={<Chatbot />} />
          {upcoming.map(({ path, label, icon }) => (
            <Route
              key={path}
              path={path}
              element={
                <section className="panel">
                  <Empty title={label} icon={icon}>
                    Coming Soon
                  </Empty>
                </section>
              }
            />
          ))}
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Route>
      </Route>
    </Routes>
  )
}
