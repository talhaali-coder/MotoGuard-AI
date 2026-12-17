import { useState, useEffect, useCallback } from "react";
import {
  Activity, CarFront, Bike, Bus, Truck, ShieldAlert,
  LayoutDashboard, ScanSearch, History, FileBarChart,
  Settings, Upload, Image, Video, CheckCircle2,
  AlertTriangle, Clock, Menu, X, Download, RefreshCw,
  ClipboardList
} from "lucide-react";
import "./App.css";

const API = "http://127.0.0.1:8000";

function App() {
  const [page, setPage] = useState("Dashboard");
  const [mode, setMode] = useState("image");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState(null);
  const [videoError, setVideoError] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [history, setHistory] = useState([]);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [evidence, setEvidence] = useState([]);
  const [evidenceLoading, setEvidenceLoading] = useState(false);
  const [evidenceError, setEvidenceError] = useState("");
  const [evidenceFilter, setEvidenceFilter] = useState("All");
  const [reviewingId, setReviewingId] = useState(null);

  const navigation = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "AI Detection", icon: ScanSearch },
    { name: "History", icon: History },
    { name: "Reports", icon: FileBarChart },
    { name: "Settings", icon: Settings },
    { name: "Evidence Management", icon: ClipboardList },
  ];

  const openDetection = () => {
    setPage("AI Detection");
    setSidebarOpen(false);
  };

  const chooseFile = (selected) => {
    if (!selected) return;
    setFile(selected);
    setPreview(URL.createObjectURL(selected));
    setResult(null);
    setError("");
  };

  const analyzeFile = async () => {
    if (!file) {
      setError("Please select an image or video first.");
      return;
    }

    setLoading(true);
    setError("");
    setVideoError("");
    setResult(null);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const endpoint = mode === "image"
        ? "/api/analysis/analyze/image"
        : "/api/analysis/analyze/video";

      const response = await fetch(`${API}${endpoint}`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Analysis failed.");
      }

      setResult(data);
      if (mode === "video" && !data.annotated_video_url) {
        setVideoError("The backend did not return an annotated video URL.");
      }
      setHistory((previous) => [
        {
          id: Date.now(),
          filename: file.name,
          type: mode,
          date: new Date().toLocaleString(),
          vehicles: data.total_vehicles ??
            data.total_vehicle_detections_across_frames ?? 0,
          violations: data.potential_helmet_violations ??
            data.potential_no_helmet_detections_across_frames ?? 0,
        },
        ...previous,
      ]);
    } catch (err) {
      setError(
        err.message.includes("Failed to fetch")
          ? "Cannot connect to backend. Make sure FastAPI is running at http://127.0.0.1:8000."
          : err.message
      );
    } finally {
      setLoading(false);
    }
  };

  const resultUrl = (path) => path ? `${API}${path}` : "";

  const loadEvidence = useCallback(async () => {
    setEvidenceLoading(true);
    setEvidenceError("");

    try {
      const response = await fetch(`${API}/api/evidence/`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load evidence.");
      }

      setEvidence(data.evidence || []);
    } catch (err) {
      setEvidenceError(err.message);
    } finally {
      setEvidenceLoading(false);
    }
  }, []);

  useEffect(() => {
    if (page === "Evidence Management") {
      loadEvidence();
    }
  }, [page, loadEvidence]);

  const updateReviewStatus = async (evidenceId, status) => {
    setReviewingId(evidenceId);
    setEvidenceError("");

    try {
      const response = await fetch(
        `${API}/api/evidence/${evidenceId}/review`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            review_status: status,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not update review status.");
      }

      await loadEvidence();
    } catch (err) {
      setEvidenceError(err.message);
    } finally {
      setReviewingId(null);
    }
  };

  const vehicleSummary = result?.vehicle_summary ||
    result?.vehicle_detection_counts || {};

  const totalVehicles = result?.total_vehicles ??
    result?.total_vehicle_detections_across_frames ?? 0;

  const totalViolations = result?.potential_helmet_violations ??
    result?.potential_no_helmet_detections_across_frames ?? 0;

  const downloadReport = () => {
    const report = {
      project: "MotoGuard AI",
      generated_at: new Date().toISOString(),
      analysis: result,
      session_history: history,
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "motoguard-report.json";
    link.click();
    URL.revokeObjectURL(url);
  };

  const renderDashboard = () => (
    <>
      <div className="welcome-row">
        <div>
          <p className="eyebrow">TRAFFIC INTELLIGENCE PLATFORM</p>
          <h1>Dashboard</h1>
          <p className="subheading">
            Monitor vehicles and identify potential road-safety violations.
          </p>
        </div>
        <button className="primary-btn" onClick={openDetection}>
          <ScanSearch size={17} /> Start Detection
        </button>
      </div>

      <div className="status-banner">
        <div className="status-icon"><Activity size={21} /></div>
        <div>
          <strong>MotoGuard AI is ready</strong>
          <p>Upload an image or video to begin traffic analysis.</p>
        </div>
        <span className="status-pill"><span /> Ready</span>
      </div>

      <div className="stats-grid">
        <StatCard icon={CarFront} label="Vehicles in Last Analysis"
          value={totalVehicles} note="Current session" />
        <StatCard icon={ShieldAlert} label="Potential Violations"
          value={totalViolations} note="Requires human review" />
        <StatCard icon={Image} label="Image Analyses"
          value={history.filter((h) => h.type === "image").length}
          note="This session" />
        <StatCard icon={Video} label="Video Analyses"
          value={history.filter((h) => h.type === "video").length}
          note="This session" />
      </div>

      <div className="content-grid">
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Vehicle Overview</h2>
              <p>Results from the latest analysis</p>
            </div>
            <CarFront size={20} />
          </div>
          <div className="vehicle-list">
            {[
              ["Car", CarFront],
              ["Motorcycle", Bike],
              ["Bus", Bus],
              ["Truck", Truck],
            ].map(([name, Icon]) => (
              <div className="vehicle-row" key={name}>
                <div className="vehicle-name">
                  <span className="vehicle-icon"><Icon size={18} /></span>
                  {name}
                </div>
                <strong>{vehicleSummary[name] ?? 0}</strong>
              </div>
            ))}
          </div>
          {!result && (
            <p className="empty-note">
              Run an analysis to display vehicle statistics here.
            </p>
          )}
        </section>

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Recent Activity</h2>
              <p>Your current session</p>
            </div>
            <Clock size={20} />
          </div>
          {history.length === 0 ? (
            <div className="empty-state">
              <History size={30} />
              <strong>No analyses yet</strong>
              <p>Your recent analyses will appear here.</p>
              <button className="text-btn" onClick={openDetection}>
                Start your first analysis
              </button>
            </div>
          ) : history.slice(0, 4).map((item) => (
            <div className="activity-row" key={item.id}>
              <span className="activity-icon">
                {item.type === "image" ? <Image size={17} /> : <Video size={17} />}
              </span>
              <div className="activity-details">
                <strong>{item.filename}</strong>
                <small>{item.date}</small>
              </div>
              <span className="activity-count">{item.vehicles} vehicles</span>
            </div>
          ))}
        </section>
      </div>

      <div className="notice">
        <AlertTriangle size={18} />
        <p>
          Detection results are AI-generated indicators, not confirmed legal
          violations. All potential violations should be reviewed by an
          authorized person.
        </p>
      </div>
    </>
  );

  const renderDetection = () => (
    <>
      <div className="welcome-row">
        <div>
          <p className="eyebrow">AI-POWERED ANALYSIS</p>
          <h1>AI Detection</h1>
          <p className="subheading">
            Upload traffic footage for vehicle and helmet detection.
          </p>
        </div>
      </div>

      <section className="panel detection-panel">
        <div className="panel-heading">
          <div>
            <h2>Choose Analysis Type</h2>
            <p>Select an image or video to process.</p>
          </div>
          <ScanSearch size={21} />
        </div>

        <div className="mode-tabs">
          <button
            className={mode === "image" ? "mode-tab active" : "mode-tab"}
            onClick={() => {
              setMode("image");
              setFile(null);
              setPreview("");
              setResult(null);
              setError("");
            }}
          >
            <Image size={18} /> Image Analysis
          </button>
          <button
            className={mode === "video" ? "mode-tab active" : "mode-tab"}
            onClick={() => {
              setMode("video");
              setFile(null);
              setPreview("");
              setResult(null);
              setError("");
            }}
          >
            <Video size={18} /> Video Analysis
          </button>
        </div>

        <label className="upload-area">
          <input
            type="file"
            accept={mode === "image"
              ? "image/jpeg,image/png"
              : "video/mp4,video/avi,video/quicktime,video/x-matroska"}
            onChange={(e) => chooseFile(e.target.files?.[0])}
          />
          <span className="upload-icon"><Upload size={27} /></span>
          <strong>{file ? file.name : `Upload ${mode}`}</strong>
          <span>
            {file
              ? "File selected successfully"
              : mode === "image"
                ? "Choose a JPG, JPEG or PNG image (maximum 10 MB)"
                : "Choose an MP4, AVI, MOV or MKV video (maximum 100 MB)"}
          </span>
          <span className="browse-btn">Browse Files</span>
        </label>

        {preview && (
          <div className="preview-section">
            <div className="preview-heading">
              <strong>Selected {mode}</strong>
              <button className="text-btn" onClick={() => {
                setFile(null);
                setPreview("");
                setResult(null);
              }}>
                Remove file
              </button>
            </div>
            {mode === "image"
              ? <img className="media-preview" src={preview} alt="Selected upload" />
              : <video className="media-preview" src={preview} controls />}
          </div>
        )}

        {error && <div className="error-message">{error}</div>}

        <button
          className="primary-btn analyze-btn"
          onClick={analyzeFile}
          disabled={!file || loading}
        >
          {loading
            ? <><RefreshCw className="spin" size={18} /> Processing...</>
            : <><ScanSearch size={18} /> Analyze {mode}</>}
        </button>
      </section>

      {result && (
        <section className="panel results-panel">
          <div className="panel-heading">
            <div>
              <h2><CheckCircle2 size={20} /> Analysis Completed</h2>
              <p>{result.message}</p>
            </div>
            <span className="status-pill"><span /> Success</span>
          </div>

          <div className="result-stats">
            <div><small>Total vehicle detections</small><strong>{totalVehicles}</strong></div>
            <div><small>Potential no-helmet detections</small><strong>{totalViolations}</strong></div>
            {result.processed_frames !== undefined && (
              <div><small>Processed video frames</small><strong>{result.processed_frames}</strong></div>
            )}
          </div>

          <h3 className="result-subtitle">Vehicle Breakdown</h3>
          <div className="breakdown-grid">
            {Object.entries(vehicleSummary).map(([name, count]) => (
              <div className="breakdown-item" key={name}>
                <span>{name}</span><strong>{count}</strong>
              </div>
            ))}
          </div>

          {mode === "image" && result.annotated_image_url && (
            <div className="preview-section">
              <h3 className="result-subtitle">AI Annotated Image</h3>
              <img
                className="media-preview"
                src={resultUrl(result.annotated_image_url)}
                alt="AI annotated analysis"
              />
              <a
                className="download-link"
                href={resultUrl(result.annotated_image_url)}
                target="_blank"
                rel="noreferrer"
              >
                <Download size={16} /> Open annotated image
              </a>
            </div>
          )}

          {mode === "video" && result.annotated_video_url && (
            <div className="preview-section">
              <h3 className="result-subtitle">AI Annotated Video</h3>

              <video
                key={result.annotated_video_url}
                className="media-preview"
                src={resultUrl(result.annotated_video_url)}
                controls
                playsInline
                preload="metadata"
                onError={() => {
                  setVideoError(
                    "The video could not play. The file may use an unsupported video codec."
                  );
                }}
              >
                Your browser does not support video playback.
              </video>

              {videoError && (
                <div className="error-message">
                  {videoError}
                </div>
              )}

              <a
                className="download-link"
                href={resultUrl(result.annotated_video_url)}
                target="_blank"
                rel="noreferrer"
              >
                <Download size={16} /> Open or download annotated video
              </a>
            </div>
          )}

          {mode === "video" && !result.annotated_video_url && (
            <div className="error-message">
              The analysis completed, but no annotated video URL was returned.
            </div>
          )}

          {result.helmet_detections?.length > 0 && (
            <>
              <h3 className="result-subtitle">Helmet Detection Results</h3>
              <div className="detection-list">
                {result.helmet_detections.map((item, index) => (
                  <div className="detection-row" key={index}>
                    <span>{item.class_name}</span>
                    <span>{(item.confidence * 100).toFixed(1)}%</span>
                    <span className={item.potential_violation ? "warning-tag" : "normal-tag"}>
                      {item.potential_violation ? "Potential violation" : "Detected"}
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}

          <p className="result-disclaimer">
            These are model detections, not verified violations. Review the
            original footage before making any enforcement decision.
          </p>
        </section>
      )}
    </>
  );


  const renderEvidence = () => {
    const filters = ["All", "Pending Review", "Approved", "Rejected"];

    const filteredEvidence = evidenceFilter === "All"
      ? evidence
      : evidence.filter(
        (item) => item.review_status === evidenceFilter
      );

    const pendingCount = evidence.filter(
      (item) => item.review_status === "Pending Review"
    ).length;

    return (
      <>
        <div className="welcome-row">
          <div>
            <p className="eyebrow">VIOLATION REVIEW CENTER</p>
            <h1>Evidence Management</h1>
            <p className="subheading">
              Review AI-detected potential violations and manage evidence records.
            </p>
          </div>

          <button
            className="primary-btn"
            onClick={loadEvidence}
            disabled={evidenceLoading}
          >
            <RefreshCw size={17} className={evidenceLoading ? "spin" : ""} />
            Refresh Evidence
          </button>
        </div>

        <div className="stats-grid evidence-stats">
          <StatCard
            icon={ClipboardList}
            label="Total Evidence"
            value={evidence.length}
            note="Saved records"
          />
          <StatCard
            icon={Clock}
            label="Pending Review"
            value={pendingCount}
            note="Awaiting human review"
          />
          <StatCard
            icon={CheckCircle2}
            label="Approved"
            value={evidence.filter((item) => item.review_status === "Approved").length}
            note="Reviewed records"
          />
          <StatCard
            icon={AlertTriangle}
            label="Rejected"
            value={evidence.filter((item) => item.review_status === "Rejected").length}
            note="Rejected records"
          />
        </div>

        <section className="panel evidence-panel">
          <div className="panel-heading">
            <div>
              <h2>Violation Evidence Records</h2>
              <p>
                {filteredEvidence.length} record(s) displayed
              </p>
            </div>
            <ClipboardList size={21} />
          </div>

          <div className="evidence-filters">
            {filters.map((filter) => (
              <button
                key={filter}
                className={
                  evidenceFilter === filter
                    ? "evidence-filter active"
                    : "evidence-filter"
                }
                onClick={() => setEvidenceFilter(filter)}
              >
                {filter}
                {filter === "All" && (
                  <span>{evidence.length}</span>
                )}
                {filter === "Pending Review" && (
                  <span>{pendingCount}</span>
                )}
              </button>
            ))}
          </div>

          {evidenceError && (
            <div className="error-message">{evidenceError}</div>
          )}

          {evidenceLoading && (
            <div className="empty-state">
              <RefreshCw size={28} className="spin" />
              <strong>Loading evidence...</strong>
              <p>Retrieving saved records from the backend.</p>
            </div>
          )}

          {!evidenceLoading && filteredEvidence.length === 0 && (
            <div className="empty-state">
              <ClipboardList size={34} />
              <strong>No evidence records found</strong>
              <p>
                {evidence.length === 0
                  ? "Run an image analysis that detects a potential violation to create evidence."
                  : "There are no records under this review filter."}
              </p>
              <button className="text-btn" onClick={loadEvidence}>
                Refresh records
              </button>
            </div>
          )}

          {!evidenceLoading && filteredEvidence.length > 0 && (
            <div className="evidence-grid">
              {filteredEvidence.map((item) => (
                <article className="evidence-card" key={item.evidence_id}>
                  <div className="evidence-image-wrap">
                    {item.evidence_image_url ? (
                      <a
                        href={resultUrl(item.evidence_image_url)}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <img
                          src={resultUrl(item.evidence_image_url)}
                          alt={`${item.violation_type} evidence`}
                          className="evidence-main-image"
                        />
                      </a>
                    ) : (
                      <div className="evidence-image-placeholder">
                        <Image size={32} />
                        <span>Evidence image unavailable</span>
                      </div>
                    )}
                  </div>

                  <div className="evidence-card-body">
                    <div className="evidence-title-row">
                      <div>
                        <p className="eyebrow">POTENTIAL VIOLATION</p>
                        <h3>{item.violation_type || "Unknown violation"}</h3>
                      </div>

                      <span
                        className={`review-badge ${item.review_status === "Approved"
                          ? "approved"
                          : item.review_status === "Rejected"
                            ? "rejected"
                            : "pending"
                          }`}
                      >
                        {item.review_status || "Pending Review"}
                      </span>
                    </div>

                    <div className="evidence-details">
                      <div>
                        <span>Source</span>
                        <strong>{item.source_type || "Image"}</strong>
                      </div>

                      {item.source_type === "Video" && (
                        <>
                          <div>
                            <span>Video frame</span>
                            <strong>
                              {typeof item.video_frame_number === "number"
                                ? item.video_frame_number
                                : "Not available"}
                            </strong>
                          </div>
                          <div>
                            <span>Video timestamp</span>
                            <strong>
                              {typeof item.video_timestamp_seconds === "number"
                                ? `${item.video_timestamp_seconds.toFixed(2)} seconds`
                                : "Not available"}
                            </strong>
                          </div>
                        </>
                      )}

                      <div>
                        <span>Vehicle</span>
                        <strong>{item.vehicle_type || "Unknown"}</strong>
                      </div>
                      <div>
                        <span>Violation confidence</span>
                        <strong>
                          {typeof item.violation_confidence === "number"
                            ? `${(item.violation_confidence * 100).toFixed(1)}%`
                            : "N/A"}
                        </strong>
                      </div>
                      <div>
                        <span>Vehicle confidence</span>
                        <strong>
                          {typeof item.vehicle_confidence === "number"
                            ? `${(item.vehicle_confidence * 100).toFixed(1)}%`
                            : "N/A"}
                        </strong>
                      </div>
                      <div>
                        <span>Number plate</span>
                        <strong>{item.number_plate || "Not detected"}</strong>
                      </div>
                      <div>
                        <span>Association</span>
                        <strong className="association-text">
                          {item.association_status || "Not available"}
                        </strong>
                      </div>
                      <div>
                        <span>Date and time</span>
                        <strong>
                          {item.timestamp
                            ? new Date(item.timestamp).toLocaleString()
                            : "Not available"}
                        </strong>
                      </div>
                    </div>

                    <div className="evidence-thumbnails">
                      {[
                        ["Rider", item.rider_image_url],
                        ["Motorcycle", item.vehicle_image_url],
                        ["Plate", item.plate_image_url],
                      ].map(([label, imagePath]) => (
                        <div className="evidence-thumbnail" key={label}>
                          {imagePath ? (
                            <a
                              href={resultUrl(imagePath)}
                              target="_blank"
                              rel="noreferrer"
                            >
                              <img src={resultUrl(imagePath)} alt={label} />
                            </a>
                          ) : (
                            <div className="thumbnail-placeholder">
                              <Image size={17} />
                            </div>
                          )}
                          <small>{label}</small>
                        </div>
                      ))}
                    </div>

                    <div className="evidence-actions">
                      <button
                        className="approve-btn"
                        disabled={
                          reviewingId === item.evidence_id ||
                          item.review_status === "Approved"
                        }
                        onClick={() =>
                          updateReviewStatus(item.evidence_id, "Approved")
                        }
                      >
                        <CheckCircle2 size={16} />
                        Approve
                      </button>

                      <button
                        className="reject-btn"
                        disabled={
                          reviewingId === item.evidence_id ||
                          item.review_status === "Rejected"
                        }
                        onClick={() =>
                          updateReviewStatus(item.evidence_id, "Rejected")
                        }
                      >
                        <X size={16} />
                        Reject
                      </button>

                      {reviewingId === item.evidence_id && (
                        <RefreshCw size={17} className="spin" />
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}

          <p className="footnote">
            Video frame and timestamp details are shown when available. Older evidence
            records created before source metadata was added may not contain these fields.
            AI detections are potential violations, not confirmed legal violations.
            Review the original footage before making any decision.
          </p>
        </section>
      </>
    );
  };


  const renderHistory = () => (
    <>
      <div className="welcome-row">
        <div>
          <p className="eyebrow">ANALYSIS RECORDS</p>
          <h1>History</h1>
          <p className="subheading">Analyses performed during this browser session.</p>
        </div>
      </div>
      <section className="panel">
        <div className="panel-heading">
          <div><h2>Recent Analyses</h2><p>{history.length} session records</p></div>
          <History size={20} />
        </div>
        {history.length === 0 ? (
          <div className="empty-state">
            <History size={32} />
            <strong>No records available</strong>
            <p>Run an image or video analysis to add a session record.</p>
            <button className="text-btn" onClick={openDetection}>Go to AI Detection</button>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>File</th><th>Type</th><th>Date</th><th>Vehicles</th><th>Potential violations</th></tr></thead>
              <tbody>
                {history.map((item) => (
                  <tr key={item.id}>
                    <td>{item.filename}</td>
                    <td>{item.type}</td>
                    <td>{item.date}</td>
                    <td>{item.vehicles}</td>
                    <td>{item.violations}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="footnote">This is temporary session history. It is not yet stored in the backend database.</p>
      </section>
    </>
  );

  const renderReports = () => (
    <>
      <div className="welcome-row">
        <div>
          <p className="eyebrow">ANALYSIS SUMMARY</p>
          <h1>Reports</h1>
          <p className="subheading">Export the current analysis and session summary.</p>
        </div>
      </div>
      <section className="panel report-panel">
        <FileBarChart size={35} />
        <h2>MotoGuard AI Report</h2>
        <p>Download a JSON report containing the latest analysis result and current session records.</p>
        <div className="report-metrics">
          <div><strong>{history.length}</strong><span>Session analyses</span></div>
          <div><strong>{totalVehicles}</strong><span>Latest vehicle detections</span></div>
          <div><strong>{totalViolations}</strong><span>Potential violations</span></div>
        </div>
        <button className="primary-btn" onClick={downloadReport}>
          <Download size={17} /> Export JSON Report
        </button>
      </section>
    </>
  );

  const renderSettings = () => (
    <>
      <div className="welcome-row">
        <div>
          <p className="eyebrow">SYSTEM CONFIGURATION</p>
          <h1>Settings</h1>
          <p className="subheading">MotoGuard AI application information.</p>
        </div>
      </div>
      <section className="panel settings-panel">
        <h2>System Information</h2>
        <div className="setting-row"><span>Application</span><strong>MotoGuard AI</strong></div>
        <div className="setting-row"><span>Backend API</span><strong>http://127.0.0.1:8000</strong></div>
        <div className="setting-row"><span>Vehicle detection</span><strong>YOLOv8 Nano</strong></div>
        <div className="setting-row"><span>Helmet detection</span><strong>ONNX model</strong></div>
        <div className="setting-row"><span>Inference device</span><strong>CPU</strong></div>
        <div className="setting-row"><span>Analysis modes</span><strong>Image & Video</strong></div>
        <div className="notice">
          <AlertTriangle size={18} />
          <p>Use authorized footage, restrict access to evidence, and have a human review potential violations.</p>
        </div>
      </section>
    </>
  );

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><ShieldAlert size={24} /></div>
          <div><strong>MotoGuard<span> AI</span></strong><small>TRAFFIC INTELLIGENCE</small></div>
          <button className="mobile-close" onClick={() => setSidebarOpen(false)}><X /></button>
        </div>

        <div className="nav-label">MAIN MENU</div>
        <nav>
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`nav-item ${page === name ? "selected" : ""}`}
              onClick={() => {
                setPage(name);
                setSidebarOpen(false);
              }}
            >
              <Icon size={19} /><span>{name}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-card">
            <span className="system-dot" />
            <div><strong>System Ready</strong><small>Local AI processing</small></div>
          </div>
          <small className="version">MOTOGUARD AI · VERSION 1.0</small>
        </div>
      </aside>

      {sidebarOpen && <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />}

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setSidebarOpen(true)}><Menu /></button>
          <div className="breadcrumb">MotoGuard AI <span>/</span> {page}</div>
          <div className="topbar-right">
            <span className="live-indicator"><span /> LOCAL SYSTEM</span>
            <div className="avatar">MG</div>
          </div>
        </header>

        <div className="page-content">
          {page === "Dashboard" && renderDashboard()}
          {page === "AI Detection" && renderDetection()}
          {page === "History" && renderHistory()}
          {page === "Evidence Management" && renderEvidence()}
          {page === "Reports" && renderReports()}
          {page === "Settings" && renderSettings()}
        </div>
      </main>
    </div>
  );
}

function StatCard({ icon: Icon, label, value, note }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <span className="stat-icon"><Icon size={19} /></span>
      </div>
      <strong className="stat-value">{value}</strong>
      <small>{note}</small>
    </div>
  );
}

export default App;