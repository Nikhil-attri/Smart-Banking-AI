import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import LoginPage from './pages/LoginPage'
import CustomerLayout from './layouts/CustomerLayout'
import EmployeeLayout from './layouts/EmployeeLayout'
import AdminLayout from './layouts/AdminLayout'
import CustomerDashboard from './pages/customer/Dashboard'
import CustomerChat from './pages/customer/Chat'
import CustomerTransactions from './pages/customer/Transactions'
import CustomerComplaints from './pages/customer/Complaints'
import CustomerAnalytics from './pages/customer/Analytics'
import CustomerForms from './pages/customer/Forms'
import CustomerVoice from './pages/customer/Voice'
import CustomerQRPay from './pages/customer/QRPay'
import CustomerSecurity from './pages/customer/Security'
import CustomerAdvisor from './pages/customer/Advisor'
import CustomerNotifications from './pages/customer/Notifications'
import EmployeeDashboard from './pages/employee/Dashboard'
import EmployeeComplaints from './pages/employee/Complaints'
import EmployeeFraud from './pages/employee/Fraud'
import EmployeeWorkflow from './pages/employee/Workflow'
import AdminDashboard from './pages/admin/Dashboard'
import AdminUsers from './pages/admin/Users'
import AdminSystem from './pages/admin/System'
import AdminChatbotML from './pages/admin/ChatbotML'

function Protected({ children, roles }: { children: React.ReactNode; roles: string[] }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="main">Loading...</div>
  if (!user) return <Navigate to="/login" replace />
  if (!roles.includes(user.role)) return <Navigate to="/login" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/customer/*"
          element={
            <Protected roles={['customer']}>
              <CustomerLayout />
            </Protected>
          }
        >
          <Route index element={<CustomerDashboard />} />
          <Route path="chat" element={<CustomerChat />} />
          <Route path="transactions" element={<CustomerTransactions />} />
          <Route path="complaints" element={<CustomerComplaints />} />
          <Route path="analytics" element={<CustomerAnalytics />} />
          <Route path="forms" element={<CustomerForms />} />
          <Route path="voice" element={<CustomerVoice />} />
          <Route path="qr" element={<CustomerQRPay />} />
          <Route path="security" element={<CustomerSecurity />} />
          <Route path="advisor" element={<CustomerAdvisor />} />
          <Route path="notifications" element={<CustomerNotifications />} />
        </Route>
        <Route
          path="/employee/*"
          element={
            <Protected roles={['employee', 'admin']}>
              <EmployeeLayout />
            </Protected>
          }
        >
          <Route index element={<EmployeeDashboard />} />
          <Route path="complaints" element={<EmployeeComplaints />} />
          <Route path="fraud" element={<EmployeeFraud />} />
          <Route path="workflow" element={<EmployeeWorkflow />} />
        </Route>
        <Route
          path="/admin/*"
          element={
            <Protected roles={['admin']}>
              <AdminLayout />
            </Protected>
          }
        >
          <Route index element={<AdminDashboard />} />
          <Route path="users" element={<AdminUsers />} />
          <Route path="system" element={<AdminSystem />} />
          <Route path="chatbot-ml" element={<AdminChatbotML />} />
        </Route>
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </AuthProvider>
  )
}
