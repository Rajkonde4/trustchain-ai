import { useEffect, useState } from "react"
import { useNavigate, useParams } from "react-router-dom"
import Navbar from "../components/Navbar"

export default function Result() {
  const { id } = useParams()
  const navigate = useNavigate()

  const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
  const FRONTEND_URL = import.meta.env.VITE_FRONTEND_URL || window.location.origin

  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [downloadError, setDownloadError] = useState("")

  // =========================
  // FETCH REPORT
  // =========================

  useEffect(() => {
    const fetchReport = async () => {
      try {
        const token =
          localStorage.getItem("token") || localStorage.getItem("access_token")

        if (!token) {
          navigate("/login")
          return
        }

        const response = await fetch(`${API_URL}/report/${id}`, {
          headers: {
            Authorization: `Bearer ${token}`
          }
        })

        if (response.status === 401) {
          localStorage.removeItem("token")
          localStorage.removeItem("access_token")
          navigate("/login")
          return
        }

        const data = await response.json()

        if (
          data?.message === "Unauthorized" ||
          data?.message === "Invalid Token" ||
          data?.detail === "Invalid or expired token"
        ) {
          localStorage.removeItem("token")
          localStorage.removeItem("access_token")
          navigate("/login")
          return
        }

        setReport(data)
      } catch (error) {
        console.error("Failed to fetch report:", error)
      } finally {
        setLoading(false)
      }
    }

    fetchReport()
  }, [id, navigate, API_URL])

  // =========================
  // HELPERS
  // =========================

  const handleDownloadReport = async () => {
    setDownloadError("")
    const token =
      localStorage.getItem("token") || localStorage.getItem("access_token") || ""
    if (!token) {
      navigate("/login")
      return
    }

    try {
      const res = await fetch(`${API_URL}/download-report/${id}`, {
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
        setDownloadError("Unable to download PDF report.")
        return
      }

      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `report_${id}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch {
      setDownloadError("Unable to download PDF report.")
    }
  }

  const handleVerifyReport = () => {
    const shareTarget = report?.verification_token || id
    window.open(`${FRONTEND_URL}/verify/${shareTarget}`, "_blank")
  }

  const getRiskStyle = (risk) => {
    if (risk === "Low") {
      return {
        text: "text-emerald-600",
        badge: "bg-emerald-50 text-emerald-700 border border-emerald-200"
      }
    }
    if (risk === "Medium") {
      return {
        text: "text-amber-600",
        badge: "bg-amber-50 text-amber-700 border border-amber-200"
      }
    }
    return {
      text: "text-rose-600",
      badge: "bg-rose-50 text-rose-700 border border-rose-200"
    }
  }

  // =========================
  // LOADING STATE
  // =========================

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center gap-4">
        <div className="w-10 h-10 border-4 border-slate-200 border-t-slate-900 rounded-full animate-spin" />
        <p className="text-slate-600 font-medium">Loading analysis report...</p>
      </div>
    )
  }

  // =========================
  // NOT FOUND STATE
  // =========================

  if (!report || report.message || report.detail) {
    return (
      <div className="min-h-screen bg-slate-50 text-slate-900">
        <Navbar />
        <div className="flex items-center justify-center px-6 py-24">
          <div className="bg-white border border-slate-200/80 p-10 rounded-2xl shadow-sm max-w-md w-full text-center">
            <h1 className="text-2xl font-bold text-slate-900">Report Not Found</h1>
            <p className="text-sm text-slate-500 mt-2">
              {report?.detail ||
                report?.message ||
                "This report does not exist or you do not have access to it."}
            </p>
            <div className="mt-6 flex items-center justify-center gap-3">
              <button
                onClick={() => navigate("/dashboard")}
                className="bg-slate-100 hover:bg-slate-200 text-slate-700 px-5 py-2.5 rounded-xl text-sm font-medium transition"
              >
                Dashboard
              </button>
              <button
                onClick={() => navigate("/upload")}
                className="bg-slate-900 hover:bg-slate-800 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition"
              >
                Upload Document
              </button>
            </div>
          </div>
        </div>
      </div>
    )
  }

  const riskStyle = getRiskStyle(report.fraud_risk)
  const reasons = Array.isArray(report.reasons) ? report.reasons : []
  const qualityIssues = Array.isArray(report.quality_issues)
    ? report.quality_issues
    : []
  const fieldsMap = report.extracted_fields || {}

  const extractedFields = [
    { label: "Name", value: fieldsMap.name },
    { label: "PAN (Masked)", value: fieldsMap.pan_number },
    { label: "ID Reference (Masked)", value: fieldsMap.aadhaar_number },
    { label: "Date of Birth (Masked)", value: fieldsMap.dob },
    { label: "Invoice Number", value: fieldsMap.invoice_number },
    { label: "Total Amount", value: fieldsMap.total_amount }
  ].filter((f) => f.value && f.value !== "Not Found")

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Navbar />

      <main className="max-w-6xl mx-auto px-6 py-10">
        {/* TOP BAR */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-8 border-b border-slate-200/80">
          <div>
            <button
              onClick={() => navigate("/dashboard")}
              className="text-sm font-medium text-slate-500 hover:text-slate-900 transition mb-3 inline-flex items-center gap-1.5"
            >
              ← Back to Dashboard
            </button>
            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-3xl font-bold tracking-tight text-slate-900">
                Document Analysis Report
              </h1>
              <span
                className={`px-3 py-1 rounded-lg text-xs font-semibold ${riskStyle.badge}`}
              >
                {report.fraud_risk || "Unknown"} Risk
              </span>
            </div>
            {report.filename && (
              <p className="text-sm text-slate-500 mt-1.5">
                File:{" "}
                <span className="font-medium text-slate-700">{report.filename}</span>
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <button
              onClick={handleDownloadReport}
              className="bg-slate-900 hover:bg-slate-800 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition shadow-sm"
            >
              Download PDF
            </button>
            <button
              onClick={handleVerifyReport}
              className="bg-white hover:bg-slate-100 text-slate-700 border border-slate-200 px-5 py-2.5 rounded-xl text-sm font-medium transition"
            >
              Public Verification
            </button>
          </div>
        </div>

        {downloadError && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {downloadError}
          </div>
        )}

        {/* SUMMARY METRIC CARDS */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-5 mt-8">
          <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Document Type</p>
            <h2 className="text-2xl font-bold text-slate-900 mt-3">
              {report.document_category || "Unknown"}
            </h2>
          </div>

          <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Fraud Risk</p>
            <h2 className={`text-2xl font-bold mt-3 ${riskStyle.text}`}>
              {report.fraud_risk || "Unknown"}
            </h2>
          </div>

          <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Verification Status</p>
            <h2 className="text-xl font-bold text-slate-900 mt-3">
              {report.verification_status || "Processed"}
            </h2>
          </div>
        </div>

        {/* EXTRACTED FIELDS */}
        {extractedFields.length > 0 && (
          <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
            <h2 className="text-lg font-semibold text-slate-900">
              Extracted Document Fields
            </h2>
            <p className="text-sm text-slate-500 mt-1">
              Masked identifiers and fields returned by the API contract
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-5">
              {extractedFields.map((field) => (
                <div
                  key={field.label}
                  className="bg-slate-50 border border-slate-100 rounded-xl p-4"
                >
                  <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                    {field.label}
                  </p>
                  <p className="text-sm font-semibold text-slate-900 mt-1 break-all">
                    {field.value}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* CAPTURE / QUALITY NOTES */}
        {qualityIssues.length > 0 && (
          <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
            <h2 className="text-lg font-semibold text-slate-900">
              Capture Quality Notes
            </h2>
            <p className="text-sm text-slate-500 mt-1">
              Informational capture notes; these do not prove forgery on their own
            </p>
            <ul className="mt-4 space-y-2.5">
              {qualityIssues.map((issue, index) => (
                <li
                  key={index}
                  className="flex items-start gap-3 text-sm text-slate-700 bg-slate-50 border border-slate-100 rounded-xl px-4 py-3"
                >
                  <span className="mt-1.5 w-2 h-2 rounded-full bg-amber-400 shrink-0" />
                  <span>{typeof issue === "string" ? issue : JSON.stringify(issue)}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* ANALYSIS FINDINGS */}
        {reasons.length > 0 && (
          <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
            <h2 className="text-lg font-semibold text-slate-900">
              Analysis Findings
            </h2>
            <p className="text-sm text-slate-500 mt-1">
              Signals and quality checks evaluated during document processing
            </p>
            <ul className="mt-4 space-y-2.5">
              {reasons.map((reason, index) => (
                <li
                  key={index}
                  className="flex items-start gap-3 text-sm text-slate-700 bg-slate-50 border border-slate-100 rounded-xl px-4 py-3"
                >
                  <span className="mt-1.5 w-2 h-2 rounded-full bg-slate-400 shrink-0" />
                  <span>{typeof reason === "string" ? reason : JSON.stringify(reason)}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* OCR TEXT PRIVACY NOTICE */}
        <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
          <h2 className="text-lg font-semibold text-slate-900">
            Extracted OCR Text
          </h2>
          <p className="text-sm text-slate-500 mt-1">
            {report.has_extracted_text
              ? "Raw OCR text is withheld from the browser response to protect sensitive data."
              : "No OCR text was recorded for this document."}
          </p>
        </div>
      </main>
    </div>
  )
}