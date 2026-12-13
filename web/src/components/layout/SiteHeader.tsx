import { Link } from "react-router"
import { HyperText } from "@/components/magicui/hyper-text"
import { containerClass } from "@/components/ui/styles"
import { cn } from "@/lib/utils"

const links = [
  { label: "Projects", to: "/#projects" },
  { label: "Skills", to: "/#skills" },
  { label: "Experience", to: "/#experience" },
  { label: "Writing", to: "/blog" },
  { label: "Contact", to: "/#contact" },
]

const linkClass = "group/link inline-block py-1"

export function SiteHeader({ title, overlay }: { title: string; overlay: boolean }) {
  return (
    <header className={cn(overlay && "absolute inset-x-0 top-0 z-10")}>
      <nav
        aria-label="Main"
        className={cn(containerClass, "flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-4")}
      >
        <Link to="/" className="font-display text-lg font-extrabold">
          {title}
        </Link>
        <ul className="flex flex-wrap gap-x-3 gap-y-1 text-[0.9rem] sm:gap-x-5 sm:text-base">
          {links.map(({ label, to }) => (
            <li key={to}>
              {to.includes("#") ? (
                <a href={to} className={linkClass}>
                  <HyperText>{label}</HyperText>
                </a>
              ) : (
                <Link to={to} className={linkClass}>
                  <HyperText>{label}</HyperText>
                </Link>
              )}
            </li>
          ))}
        </ul>
      </nav>
    </header>
  )
}
