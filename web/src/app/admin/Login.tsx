import { useState, type FormEvent } from "react"
import { ErrorText } from "@/components/admin/ErrorText"
import { headingClass, primaryButton, secondaryButton } from "@/components/admin/styles"
import { inputClass } from "@/components/ui/styles"
import { adminApi, explain } from "@/lib/admin"

export function Login({ notice, onSignedIn }: { notice?: string; onSignedIn: () => void }) {
  const [step, setStep] = useState<"password" | "code">("password")
  const [username, setUsername] = useState("")
  const [password, setPassword] = useState("")
  const [code, setCode] = useState("")
  const [problem, setProblem] = useState("")
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setProblem("")
    try {
      if (step === "password") {
        await adminApi.logIn(username, password)
        setPassword("")
        setStep("code")
      } else {
        await adminApi.logInWithCode(code.trim())
        onSignedIn()
      }
    } catch (failure) {
      setProblem(explain(failure))
    }
    setBusy(false)
  }

  function startAgain() {
    setStep("password")
    setCode("")
    setProblem("")
  }

  return (
    <main className="mx-auto max-w-sm px-5 py-10">
      <h1 className={headingClass}>Sign in</h1>
      {notice && <p className="mt-2 text-mist">{notice}</p>}
      <form onSubmit={submit} className="mt-6 flex flex-col gap-4">
        {step === "password" ? (
          <>
            <label className="block">
              Username
              <input
                key="username"
                className={inputClass}
                autoComplete="username"
                required
                maxLength={64}
                value={username}
                onChange={(event) => setUsername(event.target.value)}
              />
            </label>
            <label className="block">
              Password
              <input
                key="password"
                type="password"
                className={inputClass}
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </label>
          </>
        ) : (
          <label className="block">
            Code from your authenticator app, or a recovery code
            <input
              key="code"
              className={inputClass}
              autoComplete="one-time-code"
              autoFocus
              required
              maxLength={64}
              value={code}
              onChange={(event) => setCode(event.target.value)}
            />
          </label>
        )}
        <ErrorText message={problem} />
        <div className="flex flex-wrap gap-3">
          <button type="submit" className={primaryButton} disabled={busy}>
            {step === "password" ? "Continue" : "Sign in"}
          </button>
          {step === "code" && (
            <button type="button" className={secondaryButton} onClick={startAgain}>
              Start again
            </button>
          )}
        </div>
      </form>
    </main>
  )
}
