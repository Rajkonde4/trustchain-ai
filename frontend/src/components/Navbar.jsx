import { Link, useNavigate } from "react-router-dom"

export default function Navbar() {
  const navigate = useNavigate()
  const token =
    localStorage.getItem("token") || localStorage.getItem("access_token")

  const handleLogout = () => {
    localStorage.clear()
    navigate("/")
  }

  return (
    <nav className="sticky top-0 z-50 bg-white/95 backdrop-blur border-b border-slate-200/80">
      <div className="max-w-7xl mx-auto px-6 sm:px-8 h-16 flex items-center justify-between">
        {/* LOGO */}
        <Link
          to="/"
          className="text-xl font-bold tracking-tight text-slate-900"
        >
          TrustChain <span className="text-blue-600">AI</span>
        </Link>

        {/* NAV LINKS */}
        <div className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-600">
          <Link to="/" className="hover:text-slate-900 transition">
            Home
          </Link>

          {token && (
            <>
              <Link to="/upload" className="hover:text-slate-900 transition">
                Upload
              </Link>
              <Link to="/dashboard" className="hover:text-slate-900 transition">
                Dashboard
              </Link>
            </>
          )}
        </div>

        {/* AUTH BUTTONS */}
        <div className="flex items-center gap-3">
          {token ? (
            <button
              onClick={handleLogout}
              className="bg-rose-600 hover:bg-rose-700 transition text-white px-4 py-2 rounded-xl text-sm font-semibold shadow-sm"
            >
              Logout
            </button>
          ) : (
            <>
              <Link
                to="/login"
                className="text-slate-700 hover:text-slate-900 px-3.5 py-2 rounded-xl text-sm font-semibold transition"
              >
                Sign In
              </Link>
              <Link
                to="/signup"
                className="bg-slate-900 hover:bg-slate-800 transition text-white px-4 py-2 rounded-xl text-sm font-semibold shadow-sm"
              >
                Create Account
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  )
}