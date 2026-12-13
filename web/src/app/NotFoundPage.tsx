import { Link } from "react-router"
import { buttonClass, containerClass } from "@/components/ui/styles"
import { useTitle } from "@/lib/useTitle"
import { cn } from "@/lib/utils"

export function NotFoundPage() {
  useTitle("Page not found")

  return (
    <div className={cn(containerClass, "py-20")}>
      <h1>Page not found</h1>
      <p className="mt-4 text-mist">There is nothing at this address.</p>
      <Link to="/" className={buttonClass("primary", "mt-8")}>
        Go to the home page
      </Link>
    </div>
  )
}
