import { useState, useRef, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"

export default function Upload() {
  const navigate = useNavigate()
  const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"

  const [selectedFile, setSelectedFile] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [errorMessage, setErrorMessage] = useState("")
  const fileInputRef = useRef(null)

  // =========================
  // PROTECTED PAGE
  // =========================

  useEffect(() => {
    const token =
      localStorage.getItem("token") || localStorage.getItem("access_token")
    if (!token) {
      navigate("/login")
    }
  }, [navigate])

  // =========================
  // UPLOAD FUNCTION
  // =========================

  const uploadDocument = async (file) => {
    if (!file) return
    setErrorMessage("")

    const allowedTypes = [
      "application/pdf",
      "image/png",
      "image/jpeg",
      "image/jpg",
    ]

    if (!allowedTypes.includes(file.type)) {
      setErrorMessage("Only PDF, PNG, JPG, and JPEG files are supported.")
      return
    }

    const maxSize = 10 * 1024 * 1024
    if (file.size > maxSize) {
      setErrorMessage("File size must be under 10 MB.")
      return
    }

    setSelectedFile(file)
    setIsUploading(true)

    try {
      const token =
        localStorage.getItem("token") || localStorage.getItem("access_token")

      const formData = new FormData()
      formData.append("file", file)

      const response = await fetch(`${API_URL}/upload`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      })

      const data = await response.json()

      if (!data.success) {
        if (
          data.message === "Unauthorized" ||
          data.message === "Invalid Token"
        ) {
          localStorage.clear()
          navigate("/login")
          return
        }

        setErrorMessage(data.message || "Document upload failed.")
        setIsUploading(false)
        return
      }

      navigate(`/result/${data.data.report_id}`)
    } catch (error) {
      console.error("Upload error:", error)
      setErrorMessage("Unable to reach the verification server. Please try again.")
    } finally {
      setIsUploading(false)
    }
  }

  // =========================
  // EVENT HANDLERS
  // =========================

  const handleFileChange = (event) => {
    const file = event.target.files?.[0]
    uploadDocument(file)
  }

  const handleDragOver = (event) => {
    event.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => {
    setIsDragging(false)
  }

  const handleDrop = (event) => {
    event.preventDefault()
    setIsDragging(false)
    const file = event.dataTransfer.files?.[0]
    uploadDocument(file)
  }

  const removeFile = () => {
    setSelectedFile(null)
    setErrorMessage("")
    if (fileInputRef.current) {
      fileInputRef.current.value = ""
    }
  }

  const formatBytes = (bytes) => {
    if (!bytes) return "0 KB"
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Navbar />

      <main className="max-w-4xl mx-auto px-6 py-12">
        {/* HEADER */}
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 pb-8 border-b border-slate-200/80">
          <div>
            <button
              onClick={() => navigate("/dashboard")}
              className="text-sm font-medium text-slate-500 hover:text-slate-900 transition mb-3 inline-flex items-center gap-1.5"
            >
              ← Back to Dashboard
            </button>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900">
              Upload Document
            </h1>
            <p className="text-sm text-slate-500 mt-1.5">
              Run OCR extraction, vision checks, JPEG compression analysis, and ELA/metadata forensics.
            </p>
          </div>
          <span className="text-xs font-medium text-slate-500 bg-white border border-slate-200 px-3 py-1.5 rounded-lg self-start sm:self-auto">
            PDF, PNG, JPG · Max 10 MB
          </span>
        </div>

        {/* ERROR BANNER */}
        {errorMessage && (
          <div className="mt-6 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl px-4 py-3 text-sm font-medium flex items-center justify-between gap-4">
            <span>{errorMessage}</span>
            <button
              onClick={() => setErrorMessage("")}
              className="text-rose-500 hover:text-rose-700 text-xs font-semibold"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* DROPZONE CARD */}
        <div className="mt-8">
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`rounded-2xl p-10 sm:p-14 text-center border-2 border-dashed transition ${
              isDragging
                ? "border-blue-500 bg-blue-50/60"
                : "bg-white border-slate-300 hover:border-slate-400"
            }`}
          >
            <div className="w-14 h-14 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-5">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className="w-7 h-7 text-slate-700"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={1.8}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M12 16V4m0 0l-4 4m4-4l4 4M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2"
                />
              </svg>
            </div>

            <h2 className="text-xl font-semibold text-slate-900">
              {isUploading ? "Analyzing Document..." : "Drag & drop your document here"}
            </h2>

            <p className="text-sm text-slate-500 mt-2 max-w-md mx-auto">
              {isUploading
                ? "Running OCR, field extraction, vision quality checks, and tampering forensics..."
                : "Supports PAN cards, Aadhaar cards, invoices, and scanned PDFs or images."}
            </p>

            {isUploading ? (
              <div className="mt-8 flex flex-col items-center gap-3">
                <div className="w-10 h-10 border-4 border-slate-200 border-t-slate-900 rounded-full animate-spin" />
                <span className="text-xs font-medium text-slate-500">
                  Generating forensic report & PDF...
                </span>
              </div>
            ) : (
              <label className="inline-block mt-7 bg-slate-900 hover:bg-slate-800 transition text-white px-6 py-3 rounded-xl text-sm font-medium shadow-sm cursor-pointer">
                Browse Files
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg"
                  className="hidden"
                  onChange={handleFileChange}
                  ref={fileInputRef}
                />
              </label>
            )}

            {selectedFile && !isUploading && (
              <div className="mt-8 bg-slate-50 border border-slate-200/80 rounded-xl px-5 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 text-left">
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-slate-900 truncate">
                    {selectedFile.name}
                  </p>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {selectedFile.type || "Document"} · {formatBytes(selectedFile.size)}
                  </p>
                </div>
                <button
                  onClick={removeFile}
                  className="bg-white hover:bg-rose-50 text-rose-600 border border-slate-200 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition shrink-0"
                >
                  Remove
                </button>
              </div>
            )}
          </div>
        </div>

        {/* PIPELINE OVERVIEW */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-8">
          <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
              Step 1 · OCR & Parsing
            </p>
            <p className="text-sm font-semibold text-slate-900 mt-1.5">
              Text & Field Extraction
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Classifies document type and parses structured identifiers.
            </p>
          </div>

          <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
              Step 2 · Vision & Forensics
            </p>
            <p className="text-sm font-semibold text-slate-900 mt-1.5">
              Quality, ELA & Metadata
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Inspects blur, JPEG compression, ELA anomalies, and editor traces.
            </p>
          </div>

          <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
              Step 3 · Report & QR
            </p>
            <p className="text-sm font-semibold text-slate-900 mt-1.5">
              Verifiable PDF Output
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Generates a SHA-256 hashed PDF report with a public verification link.
            </p>
          </div>
        </div>
      </main>
    </div>
  )
}