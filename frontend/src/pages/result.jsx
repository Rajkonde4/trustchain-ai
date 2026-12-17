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
  const [copied, setCopied] = useState(false)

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

        const data = await response.json()

        if (
          data?.message === "Unauthorized" ||
          data?.message === "Invalid Token"
        ) {
          localStorage.clear()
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

  const handleDownloadReport = () => {
    const token =
      localStorage.getItem("token") || localStorage.getItem("access_token") || ""
    window.open(
      `${API_URL}/download-report/${id}?token=${encodeURIComponent(token)}`,
      "_blank"
    )
  }

  const handleVerifyReport = () => {
    window.open(`${FRONTEND_URL}/verify/${id}`, "_blank")
  }

  const handleCopyText = () => {
    if (!report?.extracted_text) return
    navigator.clipboard.writeText(report.extracted_text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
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

  const getStatusPill = (flagged) =>
    flagged
      ? "bg-amber-50 text-amber-700 border border-amber-200"
      : "bg-emerald-50 text-emerald-700 border border-emerald-200"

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

  if (!report || report.message) {
    return (
      <div className="min-h-screen bg-slate-50 text-slate-900">
        <Navbar />
        <div className="flex items-center justify-center px-6 py-24">
          <div className="bg-white border border-slate-200/80 p-10 rounded-2xl shadow-sm max-w-md w-full text-center">
            <h1 className="text-2xl font-bold text-slate-900">Report Not Found</h1>
            <p className="text-sm text-slate-500 mt-2">
              {report?.message || "This report does not exist or you do not have access to it."}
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
  const reasons = Array.isArray(report.fraud_reasons) ? report.fraud_reasons : []
  const vision = report.vision_analysis || null
  const tampering = report.tampering_analysis || null

  const extractedFields = [
    { label: "Name", value: report.name },
    { label: "PAN Number", value: report.pan_number },
    { label: "Aadhaar Number", value: report.aadhaar_number },
    { label: "Date of Birth", value: report.dob },
    { label: "Invoice Number", value: report.invoice_number },
    { label: "Total Amount", value: report.total_amount },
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
                {report.fraud_risk} Risk
              </span>
            </div>
            {report.filename && (
              <p className="text-sm text-slate-500 mt-1.5">
                File: <span className="font-medium text-slate-700">{report.filename}</span>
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

        {/* SUMMARY METRIC CARDS */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 mt-8">
          <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Document Type</p>
            <h2 className="text-2xl font-bold text-slate-900 mt-3">
              {report.document_category || "Unknown"}
            </h2>
          </div>

          <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Fraud Risk</p>
            <h2 className={`text-2xl font-bold mt-3 ${riskStyle.text}`}>
              {report.fraud_risk}
            </h2>
          </div>

          <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm">
            <p className="text-sm font-medium text-slate-500">Confidence Score</p>
            <h2 className="text-2xl font-bold text-blue-600 mt-3">
              {report.confidence_score}%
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
              Structured identifiers parsed from OCR text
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

        {/* TAMPERING & METADATA FORENSICS */}
        {tampering && (
          <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
            <h2 className="text-lg font-semibold text-slate-900">
              Tampering & Metadata Forensics
            </h2>
            <p className="text-sm text-slate-500 mt-1">
              Error Level Analysis (ELA) and file metadata inspection
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-5">
              {tampering.ela_analysis && (
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-slate-900">
                      Error Level Analysis (ELA)
                    </p>
                    <span
                      className={`px-2.5 py-0.5 rounded-md text-xs font-semibold ${getStatusPill(
                        tampering.ela_analysis.suspicious_ela
                      )}`}
                    >
                      {tampering.ela_analysis.suspicious_ela ? "Anomaly" : "Normal"}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500 mt-2">
                    Mean: {tampering.ela_analysis.ela_mean} · Max:{" "}
                    {tampering.ela_analysis.ela_max} · Hotspots:{" "}
                    {tampering.ela_analysis.hotspot_ratio}
                  </p>
                  <p className="text-sm text-slate-700 mt-2">
                    {tampering.ela_analysis.reason}
                  </p>
                </div>
              )}

              {tampering.metadata_forensics && (
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-slate-900">
                      Metadata Forensics
                    </p>
                    <span
                      className={`px-2.5 py-0.5 rounded-md text-xs font-semibold ${getStatusPill(
                        tampering.metadata_forensics.has_editing_software
                      )}`}
                    >
                      {tampering.metadata_forensics.has_editing_software
                        ? "Editor Detected"
                        : "Clean"}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500 mt-2">
                    Tools:{" "}
                    {tampering.metadata_forensics.detected_tools?.length
                      ? tampering.metadata_forensics.detected_tools.join(", ")
                      : "None"}{" "}
                    · Stripped:{" "}
                    {tampering.metadata_forensics.metadata_stripped ? "Yes" : "No"}
                  </p>
                  <p className="text-sm text-slate-700 mt-2">
                    {tampering.metadata_forensics.reason}
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* VISION & COMPRESSION ANALYSIS */}
        {vision && (
          <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
            <h2 className="text-lg font-semibold text-slate-900">
              Vision & Compression Checks
            </h2>
            <p className="text-sm text-slate-500 mt-1">
              Computer vision quality, layout, and JPEG artifact signals
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-5">
              {vision.blur_analysis && (
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
                  <p className="text-xs font-semibold text-slate-500">Blur Score</p>
                  <p className="text-lg font-bold text-slate-900 mt-1">
                    {vision.blur_analysis.blur_score}
                  </p>
                  <p className="text-xs text-slate-600 mt-1">
                    {vision.blur_analysis.reason}
                  </p>
                </div>
              )}

              {vision.brightness_analysis && (
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
                  <p className="text-xs font-semibold text-slate-500">Brightness</p>
                  <p className="text-lg font-bold text-slate-900 mt-1">
                    {vision.brightness_analysis.brightness_score}
                  </p>
                  <p className="text-xs text-slate-600 mt-1">
                    {vision.brightness_analysis.reason}
                  </p>
                </div>
              )}

              {vision.text_region_analysis && (
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
                  <p className="text-xs font-semibold text-slate-500">Text Regions</p>
                  <p className="text-lg font-bold text-slate-900 mt-1">
                    {vision.text_region_analysis.region_count}
                  </p>
                  <p className="text-xs text-slate-600 mt-1">
                    {vision.text_region_analysis.reason}
                  </p>
                </div>
              )}

              {vision.compression_analysis && (
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
                  <p className="text-xs font-semibold text-slate-500">JPEG Compression</p>
                  <p className="text-lg font-bold text-slate-900 mt-1">
                    {vision.compression_analysis.blockiness_ratio}x
                  </p>
                  <p className="text-xs text-slate-600 mt-1">
                    {vision.compression_analysis.reason}
                  </p>
                </div>
              )}
            </div>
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
                  <span>{reason}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* OCR EXTRACTED TEXT */}
        <div className="mt-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold text-slate-900">
                OCR Extracted Text
              </h2>
              <p className="text-sm text-slate-500 mt-0.5">
                Raw text extracted from the uploaded document
              </p>
            </div>
            <button
              onClick={handleCopyText}
              className="bg-slate-100 hover:bg-slate-200 text-slate-700 px-4 py-2 rounded-xl text-xs font-semibold transition"
            >
              {copied ? "Copied!" : "Copy Text"}
            </button>
          </div>

          <div className="mt-5 bg-slate-50 border border-slate-200/70 rounded-xl p-5 max-h-[460px] overflow-y-auto whitespace-pre-wrap font-mono text-sm text-slate-700 leading-relaxed">
            {report.extracted_text || "No text could be extracted from this document."}
          </div>
        </div>
      </main>
    </div>
  )
}