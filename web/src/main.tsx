import "@fontsource-variable/anybody/standard.css"
import "@fontsource-variable/atkinson-hyperlegible-next/index.css"
import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import { BrowserRouter } from "react-router"
import { App } from "@/app/App"
import "@/styles/index.css"

document.querySelectorAll("[data-server-meta]").forEach((tag) => tag.remove())

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
