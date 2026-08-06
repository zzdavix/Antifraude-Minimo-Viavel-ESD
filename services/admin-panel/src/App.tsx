import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { QuarantineQueuePage } from './pages/QuarantineQueuePage'
import { PlayerDetailPage } from './pages/PlayerDetailPage'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<QuarantineQueuePage />} />
        <Route path="/cases/:caseId" element={<PlayerDetailPage />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
