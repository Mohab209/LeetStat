import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { HelixBackground } from './components/HelixBackground'
import { Navbar } from './components/Navbar'
import { HomePage } from './pages/HomePage'
import { ProblemPage } from './pages/ProblemPage'
import { DNAPage } from './pages/DNAPage'
import { AuthPage } from './pages/AuthPage'

const queryClient = new QueryClient()

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="min-h-screen bg-dna-base text-white relative overflow-hidden">
          <HelixBackground />
          <div className="relative z-10">
            <Navbar />
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/auth" element={<AuthPage />} />
              <Route path="/problem/:id" element={<ProblemPage />} />
              <Route path="/dna" element={<DNAPage />} />
            </Routes>
          </div>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

export default App
