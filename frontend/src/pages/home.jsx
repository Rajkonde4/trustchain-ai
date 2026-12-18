import { Link } from "react-router-dom"
import Navbar from "../components/Navbar"

export default function Home() {
  const token =
    localStorage.getItem("token") || localStorage.getItem("access_token")

  const capabilities = [
    {
      title: "OCR & Field Extraction",
      desc: "Extracts text from PDFs and scans, classifies document types, and parses structured fields automatically.",
    },
    {
      title: "Vision Quality Checks",
      desc: "Evaluates blur, brightness, edge density, document contours, and suspicious crops before scoring risk.",
    },
    {
      title: "JPEG Compression Forensics",
      desc: "Measures 8x8 blockiness ratios and quantization tables to flag heavily re-compressed images.",
    },
    {
      title: "Error Level Analysis (ELA)",
      desc: "Re-encodes images to surface localized pixel-level error hotspots that warrant manual review.",
    },
    {
      title: "Metadata Inspection",
      desc: "Scans EXIF and PDF producer headers for editing software signatures like Photoshop or Canva.",
    },
    {
      title: "SHA-256 & QR Reports",
      desc: "Generates downloadable PDF forensic reports with cryptographic hashes and a public verification portal.",
    },
  ]

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Navbar />

      {/* HERO SECTION */}
      <section className="max-w-6xl mx-auto px-6 pt-16 pb-20 lg:pt-24 lg:pb-28">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          {/* LEFT COPY */}
          <div className="lg:col-span-6">
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 border border-blue-200 text-blue-700 text-xs font-semibold">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-600" />
              Document Forensics & Verification
            </span>

            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-slate-900 mt-5 leading-[1.12]">
              Verify documents with OCR, vision, and forensic checks.
            </h1>

            <p className="text-base sm:text-lg text-slate-600 mt-5 leading-relaxed">
              TrustChain AI analyzes PAN cards, Aadhaar cards, and invoices in
              seconds—combining text extraction, JPEG compression analysis,
              Error Level Analysis (ELA), and metadata inspection into a
              verifiable PDF report.
            </p>

            {/* CTA BUTTONS */}
            <div className="flex flex-wrap items-center gap-3.5 mt-8">
              {token ? (
                <>
                  <Link
                    to="/upload"
                    className="bg-slate-900 hover:bg-slate-800 text-white px-6 py-3 rounded-xl text-sm font-semibold transition shadow-sm"
                  >
                    Upload Document
                  </Link>
                  <Link
                    to="/dashboard"
                    className="bg-white hover:bg-slate-100 text-slate-700 border border-slate-200 px-6 py-3 rounded-xl text-sm font-semibold transition"
                  >
                    Open Dashboard
                  </Link>
                </>
              ) : (
                <>
                  <Link
                    to="/signup"
                    className="bg-slate-900 hover:bg-slate-800 text-white px-6 py-3 rounded-xl text-sm font-semibold transition shadow-sm"
                  >
                    Get Started Free
                  </Link>
                  <Link
                    to="/login"
                    className="bg-white hover:bg-slate-100 text-slate-700 border border-slate-200 px-6 py-3 rounded-xl text-sm font-semibold transition"
                  >
                    Sign In
                  </Link>
                </>
              )}
            </div>

            {/* SUPPORTED FORMATS */}
            <p className="text-xs text-slate-400 mt-6">
              Supports PDF, PNG, JPG & JPEG · SHA-256 hashed · Public QR verification
            </p>
          </div>

          {/* RIGHT PRODUCT PREVIEW CARD */}
          <div className="lg:col-span-6">
            <div className="bg-white border border-slate-200/90 rounded-2xl shadow-lg p-6 sm:p-7">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100">
                <div>
                  <p className="text-xs font-medium text-slate-400">
                    Sample Forensic Output
                  </p>
                  <p className="text-sm font-semibold text-slate-900 mt-0.5">
                    invoice_2026_084.pdf
                  </p>
                </div>
                <span className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                  Low Risk · 92%
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3 mt-5">
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
                    Category
                  </p>
                  <p className="text-sm font-semibold text-slate-900 mt-1">
                    Invoice
                  </p>
                </div>
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
                    Status
                  </p>
                  <p className="text-sm font-semibold text-emerald-600 mt-1">
                    Checks Passed
                  </p>
                </div>
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
                    ELA Forensics
                  </p>
                  <p className="text-sm font-semibold text-slate-900 mt-1">
                    Normal (No Hotspots)
                  </p>
                </div>
                <div className="bg-slate-50 border border-slate-100 rounded-xl p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
                    Metadata
                  </p>
                  <p className="text-sm font-semibold text-slate-900 mt-1">
                    No Editor Traces
                  </p>
                </div>
              </div>

              <div className="mt-4 bg-slate-50 border border-slate-100 rounded-xl p-3.5">
                <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
                  SHA-256 Hash
                </p>
                <p className="font-mono text-xs text-slate-600 mt-1 truncate">
                  e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="border-t border-slate-200/80 bg-white py-20">
        <div className="max-w-6xl mx-auto px-6">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-wider text-blue-600">
              How It Works
            </p>
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 mt-2">
              Three steps from upload to verifiable report
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-10">
            <div className="bg-slate-50 border border-slate-200/70 rounded-2xl p-6">
              <span className="text-xs font-bold text-blue-600">01</span>
              <h3 className="text-lg font-semibold text-slate-900 mt-2">
                Upload Document
              </h3>
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                Drop a PDF or image. TrustChain AI validates the file, computes
                a SHA-256 fingerprint, and runs OCR extraction.
              </p>
            </div>

            <div className="bg-slate-50 border border-slate-200/70 rounded-2xl p-6">
              <span className="text-xs font-bold text-blue-600">02</span>
              <h3 className="text-lg font-semibold text-slate-900 mt-2">
                Automated Forensics
              </h3>
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                Runs blur, contour, screenshot, JPEG compression, ELA, and
                metadata checks to separate quality issues from risk signals.
              </p>
            </div>

            <div className="bg-slate-50 border border-slate-200/70 rounded-2xl p-6">
              <span className="text-xs font-bold text-blue-600">03</span>
              <h3 className="text-lg font-semibold text-slate-900 mt-2">
                Share & Verify
              </h3>
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                Download a structured PDF report with full evidence tables and a
                QR code linked to the public verification page.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* CAPABILITIES GRID */}
      <section className="py-20">
        <div className="max-w-6xl mx-auto px-6">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-wider text-blue-600">
              Platform Capabilities
            </p>
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 mt-2">
              Built for transparent document review
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5 mt-10">
            {capabilities.map((item) => (
              <div
                key={item.title}
                className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm"
              >
                <h3 className="text-base font-semibold text-slate-900">
                  {item.title}
                </h3>
                <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                  {item.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* BOTTOM CTA & FOOTER */}
      <footer className="border-t border-slate-200/80 bg-white">
        <div className="max-w-6xl mx-auto px-6 py-14 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-6">
          <div>
            <h3 className="text-xl font-bold text-slate-900">
              Ready to inspect your first document?
            </h3>
            <p className="text-sm text-slate-500 mt-1">
              Create an account to upload files, review forensic breakdowns, and
              export PDF reports.
            </p>
          </div>
          <Link
            to={token ? "/upload" : "/signup"}
            className="bg-slate-900 hover:bg-slate-800 text-white px-6 py-3 rounded-xl text-sm font-semibold transition shadow-sm self-start sm:self-auto"
          >
            {token ? "Go to Upload" : "Create Free Account"}
          </Link>
        </div>

        <div className="border-t border-slate-100">
          <div className="max-w-6xl mx-auto px-6 py-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 text-xs text-slate-400">
            <p>TrustChain AI · Automated Document Verification</p>
            <p>
              Automated heuristics assist human review and do not replace
              official issuer verification.
            </p>
          </div>
        </div>
      </footer>
    </div>
  )
}