import { lazy, Suspense } from 'react'
import { Routes, Route, useLocation } from 'react-router-dom'
import Intro from './components/Intro'
import Layout from './components/Layout'
import Home from './pages/Home'
import About from './pages/About'
import Services from './pages/Services'
import ServiceCase from './pages/ServiceCase'
import Category from './pages/Category'
import Contact from './pages/Contact'
import NotFound from './pages/NotFound'

// The website admin is its own screen: no intro, no site header, and its code is only fetched here.
const AdminApp = lazy(() => import('./pages/admin/AdminApp'))

export default function App() {
  const { pathname } = useLocation()
  if (pathname === '/admin' || pathname.startsWith('/admin/')) {
    return (
      <Suspense fallback={<div className="min-h-screen bg-navy-900" />}>
        <AdminApp />
      </Suspense>
    )
  }

  return (
    <>
      {/* Overlays the site on the first visit of a session. Routes still mount
          underneath, so the page is already warm when the intro lifts. */}
      <Intro />
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="/about" element={<About />} />
          <Route path="/services" element={<Services />} />
          <Route path="/services/:slug" element={<ServiceCase />} />
          <Route path="/categories/:category" element={<Category />} />
          <Route path="/contact" element={<Contact />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </>
  )
}
