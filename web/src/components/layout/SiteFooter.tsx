import { containerClass } from "@/components/ui/styles"
import { cn } from "@/lib/utils"

export function SiteFooter() {
  return (
    <footer className={cn(containerClass, "pb-10 text-mist")}>
      <p>Content: all rights reserved. Code: MIT licence.</p>
    </footer>
  )
}
