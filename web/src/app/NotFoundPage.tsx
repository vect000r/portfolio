import { Link } from "react-router"
import { PageHero } from "@/components/layout/PageHero"
import { buttonClass } from "@/components/ui/styles"
import { useTitle } from "@/lib/useTitle"

export function NotFoundPage() {
  useTitle("Page not found")

  return (
    <PageHero title="Page not found">
      <p className="mt-6 text-mist">There is nothing at this address.</p>
      <Link to="/" className={buttonClass("primary", "mt-8 [text-shadow:none]")}>
        Go to the home page
      </Link>
    </PageHero>
  )
}
