import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import {
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from "recharts"

export default function Dashboard() {
  const navigate = useNavigate()

  const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
  const FRONTEND_URL = import.meta.env.VITE_FRONTEND_URL || window.location.origin

  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [activeSection, setActiveSection] = useState("overview")
  const [searchQuery, setSearchQuery] = useState("")

  // =========================
  // AUTH + FETCH REPORTS
  // =========================

  useEffect(() => {
    const token =
      localStorage.getItem("token") || localStorage.getItem("access_token")

    if (!token) {
      navigate("/login")
      return
    }

    fetch(`${API_URL}/reports`, {
      headers: {
        Authorization: `Bearer ${token}`
      }
    })
      .then(async (res) => {
        if (res.status === 401) {
          localStorage.removeItem("token")
          localStorage.removeItem("access_token")
          navigate("/login")
          return null
        }
        const data = await res.json()
        if (
          data?.message === "Unauthorized" ||
          data?.message === "Invalid Token" ||
          data?.detail === "Invalid or expired token"
        ) {
          localStorage.removeItem("token")
          localStorage.removeItem("access_token")
          navigate("/login")
          return null
        }
        return data
      })
      .then((data) => {
        if (!data) return
        setReports(Array.isArray(data) ? data : [])
        setLoading(false)
      })
      .catch(() => {
        setError("Failed to load dashboard data. Make sure the backend server is running.")
        setLoading(false)
      })
  }, [navigate, API_URL])

  // =========================
  // HELPERS
  // =========================

  const getReportId = (report) => report?._id || report?.id

  const handleDownloadReport = async (reportId) => {
    const token =
      localStorage.getItem("token") || localStorage.getItem("access_token") || ""
    if (!token) {
      navigate("/login")
      return
    }

    try {
      const res = await fetch(`${API_URL}/download-report/${reportId}`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      })

      if (res.status === 401) {
        localStorage.removeItem("token")
        localStorage.removeItem("access_token")
        navigate("/login")
        return
      }

      if (!res.ok) {
        setError("Unable to download PDF report.")
        return
      }

      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `report_${reportId}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch {
      setError("Unable to download PDF report.")
    }
  }

  const handleVerifyReport = (report) => {
    const target = report?.verification_token || getReportId(report)
    window.open(`${FRONTEND_URL}/verify/${target}`, "_blank")
  }

  const handleLogout = () => {
    localStorage.removeItem("token")
    localStorage.removeItem("access_token")
    navigate("/")
  }

  // =========================
  // ANALYTICS
  // =========================

  const totalUploads = reports.length
  const fraudDetected = reports.filter((r) => r.fraud_risk === "High").length
  const mediumRisk = reports.filter((r) => r.fraud_risk === "Medium").length
  const verifiedDocuments = reports.filter((r) => r.fraud_risk === "Low").length

  const passRate =
    totalUploads > 0 ? Math.round((verifiedDocuments / totalUploads) * 100) : 0

  const fraudData = [
    { risk: "Low Risk", count: verifiedDocuments, color: "#10B981" },
    { risk: "Medium Risk", count: mediumRisk, color: "#F59E0B" },
    { risk: "High Risk", count: fraudDetected, color: "#EF4444" }
  ]

  const filteredReports = reports.filter((report) => {
    const q = searchQuery.toLowerCase()
    return (
      (report.filename || "").toLowerCase().includes(q) ||
      (report.document_category || "").toLowerCase().includes(q) ||
      (report.fraud_risk || "").toLowerCase().includes(q)
    )
  })

  const navItems = [
    { id: "overview", label: "Overview" },
    { id: "uploads", label: "Upload History" },
    { id: "reports", label: "Reports" },
    { id: "analytics", label: "Fraud Analytics" },
    { id: "settings", label: "Settings" }
  ]

  const sectionTitles = {
    overview: {
      title: "Verification Overview",
      subtitle: "Real-time summary of document scans, risk levels, and verification status."
    },
    uploads: {
      title: "Upload History",
      subtitle: "Browse and filter all documents analyzed under your account."
    },
    reports: {
      title: "Reports Center",
      subtitle: "Download authenticated PDF reports or open public verification links."
    },
    analytics: {
      title: "Fraud Analytics",
      subtitle: "Distribution of low, medium, and high risk findings across your uploads."
    },
    settings: {
      title: "Account Settings",
      subtitle: "Manage your active session and authentication."
    }
  }

  const getRiskBadge = (risk) => {
    if (risk === "Low") {
      return "bg-emerald-50 text-emerald-700 border border-emerald-200"
    }
    if (risk === "Medium") {
      return "bg-amber-50 text-amber-700 border border-amber-200"
    }
    return "bg-rose-50 text-rose-700 border border-rose-200"
  }

  // =========================
  // LOADING & ERROR STATES
  // =========================

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center gap-4">
        <div className="w-10 h-10 border-4 border-slate-200 border-t-slate-900 rounded-full animate-spin" />
        <p className="text-slate-600 font-medium">Loading your dashboard...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-6">
        <div className="bg-white border border-slate-200 p-8 rounded-2xl shadow-sm max-w-md w-full text-center">
          <h1 className="text-2xl font-bold text-rose-600">Connection Error</h1>
          <p className="mt-3 text-slate-600 text-sm">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="mt-6 bg-slate-900 hover:bg-slate-800 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition"
          >
            Retry
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Navbar />

      <div className="max-w-[1440px] mx-auto flex flex-col lg:flex-row">
        {/* SIDEBAR (DESKTOP) */}
        <aside className="w-64 shrink-0 bg-white border-r border-slate-200/80 min-h-[calc(100vh-64px)] p-6 hidden lg:flex flex-col justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 px-3 mb-4">
              Workspace
            </p>
            <nav className="space-y-1.5">
              {navItems.map((item) => {
                const active = activeSection === item.id
                return (
                  <button
                    key={item.id}
                    onClick={() => setActiveSection(item.id)}
                    className={`w-full text-left px-4 py-3 rounded-xl text-sm font-medium transition flex items-center justify-between ${
                      active
                        ? "bg-slate-900 text-white shadow-sm"
                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                    }`}
                  >
                    <span>{item.label}</span>
                    {item.id === "reports" && totalUploads > 0 && (
                      <span
                        className={`text-xs px-2 py-0.5 rounded-full ${
                          active
                            ? "bg-white/20 text-white"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {totalUploads}
                      </span>
                    )}
                  </button>
                )
              })}
            </nav>
          </div>

          <button
            onClick={handleLogout}
            className="w-full text-left px-4 py-3 rounded-xl text-sm font-medium text-rose-600 hover:bg-rose-50 transition"
          >
            Sign Out
          </button>
        </aside>

        {/* MOBILE NAV */}
        <div className="lg:hidden bg-white border-b border-slate-200 px-4 py-3 flex gap-2 overflow-x-auto">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => setActiveSection(item.id)}
              className={`px-4 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition ${
                activeSection === item.id
                  ? "bg-slate-900 text-white"
                  : "bg-slate-100 text-slate-600"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {/* MAIN CONTENT */}
        <main className="flex-1 p-6 md:p-10">
          {/* HEADER */}
          <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 pb-8 border-b border-slate-200/80">
            <div>
              <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-blue-600 bg-blue-50 px-3 py-1 rounded-full">
                TrustChain AI
              </span>
              <h1 className="text-3xl md:text-4xl font-bold tracking-tight text-slate-900 mt-3">
                {sectionTitles[activeSection].title}
              </h1>
              <p className="text-slate-500 mt-1.5 text-sm md:text-base">
                {sectionTitles[activeSection].subtitle}
              </p>
            </div>
          </div>

          {/* OVERVIEW */}
          {activeSection === "overview" && (
            <div className="mt-8 space-y-8">
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-5">
                <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm">
                  <p className="text-sm font-medium text-slate-500">Total Uploads</p>
                  <p className="text-3xl font-bold text-slate-900 mt-3">{totalUploads}</p>
                  <p className="text-xs text-slate-400 mt-2">All scanned documents</p>
                </div>

                <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm">
                  <p className="text-sm font-medium text-slate-500">Low risk (no heuristic fired)</p>
                  <p className="text-3xl font-bold text-emerald-600 mt-3">{verifiedDocuments}</p>
                  <p className="text-xs text-slate-400 mt-2">Low-risk results</p>
                </div>

                <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm">
                  <p className="text-sm font-medium text-slate-500">High Risk Flagged</p>
                  <p className="text-3xl font-bold text-rose-600 mt-3">{fraudDetected}</p>
                  <p className="text-xs text-slate-400 mt-2">Requires immediate review</p>
                </div>

                <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm">
                  <p className="text-sm font-medium text-slate-500">Low-risk rate</p>
                  <p className="text-3xl font-bold text-blue-600 mt-3">{passRate}%</p>
                  <p className="text-xs text-slate-400 mt-2">Low risk share of total</p>
                </div>
              </div>

              <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                <div className="xl:col-span-2 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
                  <div className="flex items-center justify-between mb-6">
                    <div>
                      <h2 className="text-lg font-semibold text-slate-900">
                        Risk Distribution
                      </h2>
                      <p className="text-sm text-slate-500">
                        Breakdown of analyzed documents by fraud risk level
                      </p>
                    </div>
                  </div>

                  <div className="w-full h-[300px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={fraudData} barSize={56}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                        <XAxis dataKey="risk" stroke="#64748B" fontSize={13} tickLine={false} />
                        <YAxis allowDecimals={false} stroke="#64748B" fontSize={13} tickLine={false} />
                        <Tooltip
                          cursor={{ fill: "#F8FAFC" }}
                          contentStyle={{
                            borderRadius: "12px",
                            border: "1px solid #E2E8F0",
                            boxShadow: "0 4px 12px rgba(0,0,0,0.05)"
                          }}
                        />
                        <Bar dataKey="count" radius={[8, 8, 0, 0]}>
                          {fraudData.map((entry, idx) => (
                            <Cell key={idx} fill={entry.color} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 flex flex-col">
                  <h2 className="text-lg font-semibold text-slate-900">Recent Scans</h2>
                  <p className="text-sm text-slate-500 mb-5">Latest processed files</p>

                  {reports.length === 0 ? (
                    <div className="flex-1 flex items-center justify-center text-center text-slate-400 text-sm py-10">
                      No documents uploaded yet.
                    </div>
                  ) : (
                    <div className="space-y-3 flex-1">
                      {reports.slice(0, 5).map((report) => (
                        <div
                          key={getReportId(report)}
                          className="p-3.5 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-between gap-3"
                        >
                          <div className="min-w-0">
                            <p className="text-sm font-medium text-slate-900 truncate">
                              {report.filename}
                            </p>
                            <p className="text-xs text-slate-500 mt-0.5">
                              {report.document_category || "Unknown"} • {report.verification_status || "Processed"}
                            </p>
                          </div>
                          <span
                            className={`px-2.5 py-1 rounded-lg text-xs font-semibold shrink-0 ${getRiskBadge(
                              report.fraud_risk
                            )}`}
                          >
                            {report.fraud_risk || "Unknown"}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* UPLOAD HISTORY */}
          {activeSection === "uploads" && (
            <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
                <h2 className="text-lg font-semibold text-slate-900">
                  All Documents ({filteredReports.length})
                </h2>
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search filename, category, or risk..."
                  className="w-full sm:w-72 px-4 py-2 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:border-slate-400"
                />
              </div>

              {filteredReports.length === 0 ? (
                <div className="text-center py-16 text-slate-500">
                  <p className="text-lg font-semibold text-slate-800">No documents found</p>
                  <p className="text-sm mt-1">Upload a document or adjust your search filter.</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                        <th className="py-3.5 pr-4">Document</th>
                        <th className="py-3.5 px-4">Category</th>
                        <th className="py-3.5 px-4">Status</th>
                        <th className="py-3.5 pl-4 text-right">Risk</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 text-sm">
                      {filteredReports.map((report) => (
                        <tr
                          key={getReportId(report)}
                          onClick={() => navigate(`/result/${getReportId(report)}`)}
                          className="hover:bg-slate-50/80 transition cursor-pointer"
                        >
                          <td className="py-4 pr-4 font-medium text-slate-900">
                            {report.filename}
                          </td>
                          <td className="py-4 px-4 text-slate-600">
                            {report.document_category || "Unknown"}
                          </td>
                          <td className="py-4 px-4 text-slate-600">
                            {report.verification_status || "Processed"}
                          </td>
                          <td className="py-4 pl-4 text-right">
                            <span
                              className={`px-3 py-1 rounded-lg text-xs font-semibold ${getRiskBadge(
                                report.fraud_risk
                              )}`}
                            >
                              {report.fraud_risk || "Unknown"}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* REPORTS */}
          {activeSection === "reports" && (
            <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
                <h2 className="text-lg font-semibold text-slate-900">
                  Generated Reports ({filteredReports.length})
                </h2>
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Filter reports..."
                  className="w-full sm:w-72 px-4 py-2 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:border-slate-400"
                />
              </div>

              {filteredReports.length === 0 ? (
                <div className="text-center py-16 text-slate-500">
                  <p className="text-lg font-semibold text-slate-800">No reports available</p>
                  <p className="text-sm mt-1">Upload a document to generate a PDF report.</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {filteredReports.map((report) => {
                    const reportId = getReportId(report)
                    return (
                      <div
                        key={reportId}
                        className="border border-slate-200/80 rounded-xl p-5 flex flex-col md:flex-row md:items-center md:justify-between gap-4 hover:border-slate-300 transition"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-3 flex-wrap">
                            <h3 className="text-base font-semibold text-slate-900 truncate">
                              {report.filename}
                            </h3>
                            <span
                              className={`px-2.5 py-0.5 rounded-lg text-xs font-semibold ${getRiskBadge(
                                report.fraud_risk
                              )}`}
                            >
                              {report.fraud_risk || "Unknown"} Risk
                            </span>
                          </div>
                          <p className="text-sm text-slate-500 mt-1">
                            {report.document_category || "Unknown"} • {report.verification_status || "Analyzed"}
                          </p>
                        </div>

                        <div className="flex items-center gap-3 shrink-0">
                          <button
                            onClick={() => handleDownloadReport(reportId)}
                            className="bg-slate-900 hover:bg-slate-800 text-white px-4 py-2.5 rounded-xl text-sm font-medium transition"
                          >
                            Download PDF
                          </button>
                          <button
                            onClick={() => handleVerifyReport(report)}
                            className="bg-slate-100 hover:bg-slate-200 text-slate-700 px-4 py-2.5 rounded-xl text-sm font-medium transition"
                          >
                            Verify Link
                          </button>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          )}

          {/* ANALYTICS */}
          {activeSection === "analytics" && (
            <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
              <h2 className="text-lg font-semibold text-slate-900">
                Fraud Risk Distribution
              </h2>
              <p className="text-sm text-slate-500 mt-1">
                Total count of documents categorized by risk tier
              </p>

              <div className="w-full h-[380px] mt-8">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={fraudData} barSize={72}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                    <XAxis dataKey="risk" stroke="#64748B" fontSize={13} tickLine={false} />
                    <YAxis allowDecimals={false} stroke="#64748B" fontSize={13} tickLine={false} />
                    <Tooltip
                      cursor={{ fill: "#F8FAFC" }}
                      contentStyle={{
                        borderRadius: "12px",
                        border: "1px solid #E2E8F0",
                        boxShadow: "0 4px 12px rgba(0,0,0,0.05)"
                      }}
                    />
                    <Bar dataKey="count" radius={[10, 10, 0, 0]}>
                      {fraudData.map((entry, idx) => (
                        <Cell key={idx} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* SETTINGS */}
          {activeSection === "settings" && (
            <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 max-w-xl">
              <h2 className="text-lg font-semibold text-slate-900">Session Management</h2>
              <p className="text-sm text-slate-500 mt-1">
                Signing out clears your stored authentication token from this browser.
              </p>
              <button
                onClick={handleLogout}
                className="mt-6 bg-rose-600 hover:bg-rose-700 text-white px-6 py-2.5 rounded-xl text-sm font-semibold transition"
              >
                Logout
              </button>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}