import { useState } from "react"
import { Link, useNavigate } from "react-router-dom"

export default function Signup() {
  const navigate = useNavigate()
  const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"

  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const [success, setSuccess] = useState("")

  const extractErrorMessage = (data) => {
    if (typeof data?.detail === "string" && data.detail) return data.detail
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      const first = data.detail[0]
      if (typeof first === "string") return first
      if (typeof first?.msg === "string") return first.msg
    }
    return data?.message || "Signup failed."
  }

  const handleSignup = async (e) => {
    e.preventDefault()

    if (!name.trim() || !email.trim() || !password) {
      setError("Please fill in all fields.")
      return
    }

    if (password.length < 8) {
      setError("Password must be at least 8 characters.")
      return
    }

    setLoading(true)
    setError("")
    setSuccess("")

    try {
      const response = await fetch(`${API_URL}/signup`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: name.trim(),
          email: email.trim(),
          password,
        }),
      })

      let data = {}
      try {
        data = await response.json()
      } catch {
        data = {}
      }

      if (response.ok && (data.success || data.message === "Signup successful")) {
        setSuccess("Account created. Redirecting to login...")
        setTimeout(() => navigate("/login"), 1000)
      } else {
        setError(extractErrorMessage(data))
      }
    } catch (err) {
      console.error("Signup error:", err)
      setError("Unable to reach the server. Please try again.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex items-center justify-center px-6 py-12">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <Link to="/" className="text-2xl font-bold tracking-tight text-slate-900">
            TrustChain <span className="text-blue-600">AI</span>
          </Link>
          <p className="text-sm text-slate-500 mt-1.5">
            Create your document verification workspace
          </p>
        </div>

        <div className="bg-white border border-slate-200/80 rounded-2xl shadow-sm p-8">
          <h1 className="text-xl font-bold text-slate-900">Create Account</h1>
          <p className="text-sm text-slate-500 mt-1">
            Get started with AI-powered document forensics.
          </p>

          {error && (
            <div className="mt-5 bg-rose-50 border border-rose-200 text-rose-700 px-4 py-3 rounded-xl text-sm font-medium">
              {error}
            </div>
          )}

          {success && (
            <div className="mt-5 bg-emerald-50 border border-emerald-200 text-emerald-700 px-4 py-3 rounded-xl text-sm font-medium">
              {success}
            </div>
          )}

          <form onSubmit={handleSignup} className="mt-6 space-y-5">
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Full Name
              </label>
              <input
                type="text"
                autoComplete="name"
                placeholder="Your name"
                className="w-full mt-1.5 px-4 py-3 rounded-xl border border-slate-200 bg-slate-50/50 text-sm text-slate-900 outline-none focus:bg-white focus:border-slate-900 transition"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700">
                Email
              </label>
              <input
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                className="w-full mt-1.5 px-4 py-3 rounded-xl border border-slate-200 bg-slate-50/50 text-sm text-slate-900 outline-none focus:bg-white focus:border-slate-900 transition"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700">
                Password
              </label>
              <input
                type="password"
                autoComplete="new-password"
                placeholder="At least 8 characters"
                className="w-full mt-1.5 px-4 py-3 rounded-xl border border-slate-200 bg-slate-50/50 text-sm text-slate-900 outline-none focus:bg-white focus:border-slate-900 transition"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-slate-900 hover:bg-slate-800 disabled:opacity-60 transition text-white py-3 rounded-xl text-sm font-semibold shadow-sm"
            >
              {loading ? "Creating Account..." : "Create Account"}
            </button>
          </form>

          <p className="text-center text-sm text-slate-500 mt-6">
            Already have an account?{" "}
            <Link
              to="/login"
              className="text-blue-600 font-semibold hover:underline"
            >
              Sign In
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}