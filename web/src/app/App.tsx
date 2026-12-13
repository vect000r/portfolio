import { Route, Routes } from "react-router"
import { HomePage } from "@/app/HomePage"
import { NotFoundPage } from "@/app/NotFoundPage"
import { Layout } from "@/components/layout/Layout"

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
