import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { NavBar } from './components/NavBar'
import { QuarantineQueuePage } from './pages/QuarantineQueuePage'
import { PlayerDetailPage } from './pages/PlayerDetailPage'
import { FeatureFlagsPage } from './pages/FeatureFlagsPage'
import { NotificationsPage } from './pages/NotificationsPage'

function App() {
  return (
    <BrowserRouter>
      <NavBar />
      <Routes>
        <Route path="/" element={<QuarantineQueuePage />} />
        <Route path="/cases/:caseId" element={<PlayerDetailPage />} />
        <Route path="/flags" element={<FeatureFlagsPage />} />
        <Route path="/notifications" element={<NotificationsPage />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
