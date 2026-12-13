import { useEffect, useState } from "react"
import { Route, Routes } from "react-router"
import { AdminLayout } from "@/app/admin/AdminLayout"
import { BlogPage } from "@/app/admin/BlogPage"
import { Login } from "@/app/admin/Login"
import { PostRoute } from "@/app/admin/PostEditor"
import { ResourcePage } from "@/app/admin/ResourcePage"
import { SitePage } from "@/app/admin/SitePage"
import { StatsPage } from "@/app/admin/StatsPage"
import { resources } from "@/components/admin/resources"
import { secondaryButton } from "@/components/admin/styles"
import { Loading } from "@/components/ui/Status"
import { adminApi, explain, SIGNED_OUT } from "@/lib/admin"
import { ApiError } from "@/lib/api"
import { useTitle } from "@/lib/useTitle"

type Status = "checking" | "signed-out" | "signed-in" | "expired" | "failed"

export function AdminApp() {
  const [status, setStatus] = useState<Status>("checking")
  const [problem, setProblem] = useState("")
  useTitle("Admin")

  useEffect(() => {
    const expire = () => setStatus((current) => (current === "signed-in" ? "expired" : current))
    window.addEventListener(SIGNED_OUT, expire)
    return () => window.removeEventListener(SIGNED_OUT, expire)
  }, [])

  useEffect(() => {
    if (status !== "checking") return
    adminApi.session().then(
      () => setStatus("signed-in"),
      (error: unknown) => {
        if (error instanceof ApiError && error.status === 401) {
          setStatus("signed-out")
        } else {
          setProblem(explain(error))
          setStatus("failed")
        }
      },
    )
  }, [status])

  if (status === "checking") return <Loading />
  if (status === "failed") {
    return (
      <main className="mx-auto max-w-md px-5 py-10">
        <p role="alert">Error: {problem}</p>
        <button type="button" className={`mt-4 ${secondaryButton}`} onClick={() => setStatus("checking")}>
          Try again
        </button>
      </main>
    )
  }
  if (status === "signed-out") return <Login onSignedIn={() => setStatus("signed-in")} />

  return (
    <>
      {status === "expired" && (
        <Login
          notice="Your session ended. Sign in again; what you typed is kept."
          onSignedIn={() => setStatus("signed-in")}
        />
      )}
      <div hidden={status === "expired"}>
        <Routes>
          <Route element={<AdminLayout onSignedOut={() => setStatus("signed-out")} />}>
            {resources.map((resource, index) => (
              <Route
                key={resource.path}
                {...(index === 0 ? { index: true } : { path: resource.path })}
                element={<ResourcePage key={resource.path} resource={resource} />}
              />
            ))}
            <Route path="blog" element={<BlogPage />} />
            <Route path="blog/new" element={<PostRoute />} />
            <Route path="blog/:id" element={<PostRoute />} />
            <Route path="site" element={<SitePage />} />
            <Route path="stats" element={<StatsPage />} />
            <Route path="*" element={<p>There is no admin page at this address.</p>} />
          </Route>
        </Routes>
      </div>
    </>
  )
}
