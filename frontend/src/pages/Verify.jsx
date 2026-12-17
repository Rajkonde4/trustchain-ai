import { useEffect, useState } from "react"
import { Link, useParams } from "react-router-dom"

export default function Verify() {
  const { id } = useParams()
  const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"

  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [copiedHash, setCopiedHash] = useState(false)

  useEffect(() => {
    const fetchVerification = async () => {
      try {
        const res = await fetch(`${API_URL}/verify/${id}`)
        const data = await res.json()
        setReport(data)
      } catch (error) {
        console.error("Verification fetch error:", error)
      } finally {
        setLoading(false)
      }
    }

    fetchVerification()
  }, [id, API_URL])

  const handleCopyHash = () => {
    if (!report?.document_hash) return
    navigator.clipboard.writeText(report.document_hash)
    setCopiedHash(true)
    setTimeout(() => setCopiedHash(false), 2000)
  }

  // =========================
  // LOADING STATE
  // =========================

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center gap-4">
        <div className="w-10 h-10 border-4 border-slate-200 border-t-slate-900 rounded-full animate-spin" />
        <p className="text-sm font-medium text-slate-600">
          Verifying TrustChain AI record...
        </p>
      </div>
    )
  }

  // =========================
  // INVALID / NOT FOUND STATE
  // =========================

  if (!report || report.message) {
    return (
      <div className="min-h-screen bg-slate-50 text-slate-900 flex items-center justify-center px-6 py-16">
        <div className="bg-white border border-slate-200/80 rounded-2xl shadow-sm p-10 max-w-md w-full text-center">
          <div className="w-14 h-14 rounded-2xl bg-rose-50 border border-rose-200 flex items-center justify-center mx-auto text-rose-600 text-2xl font-bold">
            !
          </div>
          <h1 className="text-2xl font-bold text-slate-900 mt-5">
            Record Not Found
          </h1>
          <p className="text-sm text-slate-500 mt-2">
            {report?.message ||
              "This verification ID does not match any record in TrustChain AI."}
          </p>
          <Link
            to="/"
            className="inline-block mt-6 bg-slate-900 hover:bg-slate-800 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition"
          >
            Go to TrustChain AI
          </Link>
        </div>
      </div>
    )
  }

  // =========================
  // RISK STYLES
  // =========================

  const riskStyles = {
    Low: {
      badge: "bg-emerald-50 text-emerald-700 border border-emerald-200",
      text: "text-emerald-600",
      title: "Checks Passed",
      subtitle: "Automated format, OCR, and visual checks passed with low risk.",
    },
    Medium: {
      badge: "bg-amber-50 text-amber-700 border border-amber-200",
      text: "text-amber-600",
      title: "Review Recommended",
      subtitle: "Quality or heuristic signals were flagged for manual review.",
    },
    High: {
      badge: "bg-rose-50 text-rose-700 border border-rose-200",
      text: "text-rose-600",
      title: "High Risk Flagged",
      subtitle: "Significant anomalies or missing fields were detected.",
    },
  }

  const currentRisk = riskStyles[report.fraud_risk] || riskStyles.Medium

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col justify-between px-6 py-12">
      <main className="max-w-3xl w-full mx-auto">
        {/* TOP BRAND BAR */}
        <div className="flex items-center justify-between mb-6">
          <Link to="/" className="text-lg font-bold tracking-tight text-slate-900">
            TrustChain <span className="text-blue-600">AI</span>
          </Link>
          <span className="text-xs font-medium text-slate-500 bg-white border border-slate-200 px-3 py-1 rounded-lg">
            Public Verification Portal
          </span>
        </div>

        {/* MAIN CARD */}
        <div className="bg-white border border-slate-200/80 rounded-2xl shadow-sm p-8 sm:p-10">
          {/* STATUS HEADER */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-8 border-b border-slate-200/80">
            <div>
              <span
                className={`inline-block px-3 py-1 rounded-lg text-xs font-semibold ${currentRisk.badge}`}
              >
                {report.fraud_risk} Risk
              </span>
              <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 mt-3">
                {currentRisk.title}
              </h1>
              <p className="text-sm text-slate-500 mt-1.5">
                {currentRisk.subtitle}
              </p>
            </div>

            <div className="text-left sm:text-right shrink-0">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                Confidence Score
              </p>
              <p className="text-3xl font-bold text-blue-600 mt-1">
                {report.confidence_score}%
              </p>
            </div>
          </div>

          {/* METRIC GRID */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-8">
            <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                Verification Status
              </p>
              <p className="text-base font-semibold text-slate-900 mt-1.5">
                {report.verification_status || "Processed"}
              </p>
            </div>

            <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                Document Category
              </p>
              <p className="text-base font-semibold text-slate-900 mt-1.5">
                {report.document_category || "Unknown"}
              </p>
            </div>

            <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                Fraud Risk
              </p>
              <p className={`text-base font-semibold mt-1.5 ${currentRisk.text}`}>
                {report.fraud_risk}
              </p>
            </div>
          </div>

          {/* DOCUMENT HASH */}
          <div className="mt-6 bg-slate-50 border border-slate-100 rounded-xl p-4">
            <div className="flex items-center justify-between gap-4">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                SHA-256 Document Hash
              </p>
              <button
                onClick={handleCopyHash}
                className="text-xs font-semibold text-slate-600 hover:text-slate-900 bg-white border border-slate-200 px-2.5 py-1 rounded-lg transition"
              >
                {copiedHash ? "Copied!" : "Copy"}
              </button>
            </div>
            <p className="font-mono text-xs text-slate-700 mt-2 break-all">
              {report.document_hash || "Unavailable"}
            </p>
          </div>

          {/* DISCLAIMER */}
          <p className="text-xs text-slate-400 mt-8 pt-6 border-t border-slate-100 leading-relaxed">
            This record confirms the document hash and automated OCR, vision, and
            forensic analysis stored in TrustChain AI. Automated checks assist
            human review and do not constitute official government issuer
            verification.
          </p>
        </div>
      </main>
    </div>
  )
}