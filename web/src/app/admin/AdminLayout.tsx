import { useState } from "react"
import { Link, NavLink, Outlet } from "react-router"
import { DemoBanner } from "@/components/admin/DemoBanner"
import { ErrorText } from "@/components/admin/ErrorText"
import { resources } from "@/components/admin/resources"
import { secondaryButton } from "@/components/admin/styles"
import { containerClass } from "@/components/ui/styles"
import { adminApi, explain } from "@/lib/admin"

const links = [
  ...resources.map((resource, index) => ({
    to: index === 0 ? "/admin" : `/admin/${resource.path}`,
    label: resource.title,
  })),
  { to: "/admin/blog", label: "Blog" },
  { to: "/admin/site", label: "Site" },
  { to: "/admin/stats", label: "Stats" },
]

export function AdminLayout({ onSignedOut }: { onSignedOut: () => void }) {
  const [problem, setProblem] = useState("")

  async function signOut() {
    setProblem("")
    try {
      await adminApi.logOut()
      onSignedOut()
    } catch (failure) {
      setProblem(explain(failure))
    }
  }

  return (
    <div className={`${containerClass} py-6`}>
      <header className="flex flex-wrap items-center gap-x-6 gap-y-3 border-b border-border pb-4">
        <nav aria-label="Admin" className="flex flex-wrap gap-x-4 gap-y-2">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.to === "/admin"}
              className="underline-offset-4 hover:underline aria-[current=page]:font-bold aria-[current=page]:underline"
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-4">
          <Link to="/" className="underline">
            View site
          </Link>
          <button type="button" className={secondaryButton} onClick={signOut}>
            Sign out
          </button>
        </div>
      </header>
      <DemoBanner />
      <ErrorText message={problem} />
      <main className="py-6">
        <Outlet />
      </main>
    </div>
  )
}
