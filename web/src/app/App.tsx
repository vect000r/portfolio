import { lazy, Suspense } from "react"
import { Route, Routes } from "react-router"
import { HomePage } from "@/app/HomePage"
import { NotFoundPage } from "@/app/NotFoundPage"
import { ProjectPage } from "@/app/ProjectPage"
import { Layout } from "@/components/layout/Layout"
import { Loading } from "@/components/ui/Status"
import { useHitBeacon } from "@/lib/useHitBeacon"

const AdminApp = lazy(() => import("@/app/admin/AdminApp").then((module) => ({ default: module.AdminApp })))

export function App() {
  useHitBeacon()
  return (
    <Routes>
      <Route
        path="admin/*"
        element={
          <Suspense fallback={<Loading />}>
            <AdminApp />
          </Suspense>
        }
      />
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="projects/:slug" element={<ProjectPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
