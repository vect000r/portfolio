import { Route, Routes } from "react-router"
import { HomePage } from "@/app/HomePage"
import { NotFoundPage } from "@/app/NotFoundPage"
import { ProjectPage } from "@/app/ProjectPage"
import { Layout } from "@/components/layout/Layout"

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="projects/:slug" element={<ProjectPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
