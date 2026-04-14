import { lazy, Suspense, useEffect, useRef } from 'react'
import { HashRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { AnimatePresence } from 'framer-motion'
import Sidebar from './components/Sidebar'

const Overview = lazy(() => import('./pages/Overview'))
const BrandComparison = lazy(() => import('./pages/BrandComparison'))
const ProductDrilldown = lazy(() => import('./pages/ProductDrilldown'))
const AgentInsights = lazy(() => import('./pages/AgentInsights'))

function AppShell() {
  const location = useLocation()
  const mainRef = useRef(null)

  useEffect(() => {
    if (mainRef.current) mainRef.current.scrollTo({ top: 0, behavior: 'auto' })
  }, [location.pathname])

  return (
    <div className="app-shell">
      <Sidebar />
      <main ref={mainRef} className="app-main">
        <Suspense fallback={<div className="route-loader">Loading dashboard…</div>}>
          <AnimatePresence mode="wait" initial={false}>
            <Routes location={location} key={location.pathname}>
              <Route path="/" element={<Navigate to="/overview" replace />} />
              <Route path="/overview" element={<Overview />} />
              <Route path="/comparison" element={<BrandComparison />} />
              <Route path="/products" element={<ProductDrilldown />} />
              <Route path="/insights" element={<AgentInsights />} />
            </Routes>
          </AnimatePresence>
        </Suspense>
      </main>
    </div>
  )
}

export default function App() {
  return (
    <HashRouter>
      <AppShell />
    </HashRouter>
  )
}
