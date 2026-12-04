
import { useEffect, useRef, useState } from "react";
import "./App.css";
import Chat from "./Chat";
import Auth from "./Auth";

const API = "/api/v1";

function formatFileSize(bytes) {
  if (!bytes) return "0 KB";
  return `${(bytes / 1024).toFixed(1)} KB`;
}

function getAuthHeaders() {
  const token = localStorage.getItem("access_token");

  return token
    ? { Authorization: `Bearer ${token}` }
    : {};
}

function App() {
  const fileInputRef = useRef(null);

  const [user, setUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);

  const [file, setFile] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  // Load documents using the authentication token.
  async function loadDocuments() {
    try {
      const response = await fetch(`${API}/documents/`, {
        headers: getAuthHeaders(),
      });

      if (!response.ok) {
        throw new Error("Unable to load documents.");
      }

      const data = await response.json();
      setDocuments(data.documents || []);
    } catch (err) {
      setError(err.message || "Could not connect to the backend.");
    } finally {
      setLoading(false);
    }
  }

  // Verify the saved login session when the application opens.
  useEffect(() => {
    async function verifySession() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setUser(null);
        setLoading(false);
        setAuthChecking(false);
        return;
      }

      try {
        const response = await fetch(`${API}/auth/me`, {
          headers: getAuthHeaders(),
        });

        if (!response.ok) {
          throw new Error("Session expired");
        }

        const currentUser = await response.json();

        setUser(currentUser);
        localStorage.setItem(
          "user",
          JSON.stringify(currentUser)
        );

        await loadDocuments();
      } catch {
        localStorage.removeItem("access_token");
        localStorage.removeItem("user");

        setUser(null);
        setDocuments([]);
        setLoading(false);
      } finally {
        setAuthChecking(false);
      }
    }

    verifySession();
  }, []);

  // Called after successful login or signup.
  function handleLogin(loggedInUser) {
    setUser(loggedInUser);
    setMessage("");
    setError("");
    setLoading(true);

    loadDocuments();
  }

  // Logout the current user.
  function handleLogout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");

    setUser(null);
    setDocuments([]);
    setFile(null);
    setMessage("");
    setError("");
    setLoading(false);
  }

  function selectFile(selectedFile) {
    setMessage("");
    setError("");

    if (!selectedFile) return;

    if (!selectedFile.name.toLowerCase().endsWith(".pdf")) {
      setFile(null);
      setError("Only PDF files are supported.");
      return;
    }

    setFile(selectedFile);
  }

  function handleFileChange(event) {
    selectFile(event.target.files?.[0]);
  }

  function handleDrop(event) {
    event.preventDefault();
    setDragging(false);
    selectFile(event.dataTransfer.files?.[0]);
  }

  async function handleUpload() {
    if (!file || uploading) return;

    setUploading(true);
    setMessage("");
    setError("");

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(`${API}/documents/upload`, {
        method: "POST",
        headers: getAuthHeaders(),
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        const detail = data.detail;

        const errorMessage =
          typeof detail === "string"
            ? detail
            : detail?.message || "Document upload failed.";

        throw new Error(errorMessage);
      }

      setMessage(
        `${data.filename || file.name} uploaded successfully.`
      );

      setFile(null);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }

      await loadDocuments();
    } catch (err) {
      setError(err.message || "Upload failed. Check your backend.");
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(documentId, filename) {
    const confirmed = window.confirm(
      `Delete "${filename}" permanently?`
    );

    if (!confirmed) return;

    setDeletingId(documentId);
    setError("");
    setMessage("");

    try {
      const response = await fetch(
        `${API}/documents/${documentId}`,
        {
          method: "DELETE",
          headers: getAuthHeaders(),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Document deletion failed.");
      }

      setMessage("Document deleted successfully.");
      await loadDocuments();
    } catch (err) {
      setError(err.message || "Could not delete document.");
    } finally {
      setDeletingId(null);
    }
  }

  // Show a loading screen while checking the saved session.
  if (authChecking) {
    return (
      <div className="auth-loading">
        Checking authentication...
      </div>
    );
  }

  // Show login/signup when no valid session exists.
  if (!user) {
    return <Auth onLogin={handleLogin} />;
  }

  return (
    <div className="app-shell">

      <aside className="sidebar">

        <button
          className="brand"
          onClick={() => window.location.reload()}
          title="Return to workspace"
          style={{
            border: "none",
            background: "transparent",
            textAlign: "left",
            width: "100%",
            cursor: "pointer",
            font: "inherit",
            color: "inherit",
          }}
        >
          <div className="brand-icon">K</div>

          <div>
            <h2>Knowbase</h2>
            <span>Knowledge Intelligence</span>
          </div>
        </button>

        <div className="sidebar-label">WORKSPACE</div>

        <button
          className="nav-item active"
          onClick={() => {
            document
              .getElementById("documents-section")
              ?.scrollIntoView({
                behavior: "smooth",
                block: "start",
              });

            loadDocuments();
          }}
          title="Go to documents"
        >
          <span className="nav-icon">▦</span>
          Documents
        </button>

        <div className="sidebar-bottom">

          <a
            className="sidebar-status"
            href="http://127.0.0.1:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            title="Open backend API documentation"
            style={{
              textDecoration: "none",
              color: "inherit",
              cursor: "pointer",
            }}
          >
            <span className="status-dot" />
            Backend connected
          </a>

          <p>Enterprise Knowledge Platform</p>

          <span className="version">
            Local workspace · v1.0
          </span>
        </div>
      </aside>

      <main className="main-content">

        <header className="topbar">

          <div className="breadcrumb">
            Workspace <span>/</span> Documents
          </div>

          <div className="topbar-right">

            <span className="topbar-badge">
              <span className="status-dot" />
              API workspace
            </span>

            <span>{user.name}</span>

            <button
              className="text-button"
              type="button"
              onClick={handleLogout}
            >
              Logout
            </button>

            <div className="avatar">
              {user.name?.charAt(0).toUpperCase()}
            </div>

          </div>
        </header>

        <div className="dashboard">

          <section className="welcome-section">

            <div>
              <div className="eyebrow">
                YOUR KNOWLEDGE WORKSPACE
              </div>

              <h1>
                Your documents.
                <br />
                <span>Your intelligence.</span>
              </h1>

              <p className="welcome-description">
                Upload your knowledge base and turn documents
                into answers with AI-powered search.
              </p>
            </div>

            <div className="hero-decoration">
              <div className="hero-orbit orbit-one" />
              <div className="hero-orbit orbit-two" />
              <div className="hero-core">✦</div>
              <div className="floating-card card-one">PDF</div>
              <div className="floating-card card-two">AI</div>
            </div>

          </section>

          <section className="stats-row">

            <div className="stat-card">
              <div className="stat-icon purple">▤</div>
              <div>
                <span className="stat-label">Total documents</span>
                <h3>{documents.length}</h3>
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon blue">⌘</div>
              <div>
                <span className="stat-label">Indexed chunks</span>
                <h3>
                  {documents.reduce(
                    (total, doc) => total + (doc.total_chunks || 0),
                    0
                  )}
                </h3>
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon green">✓</div>
              <div>
                <span className="stat-label">System status</span>
                <h3 className="status-text">Operational</h3>
              </div>
            </div>

          </section>

          <section className="upload-section">

            <div className="section-heading">
              <div>
                <h2>Upload documents</h2>
                <p>Add PDFs to your AI knowledge base.</p>
              </div>

              <span className="supported-format">
                PDF supported
              </span>
            </div>

            <div
              className={`upload-zone ${dragging ? "dragging" : ""}`}
              onDragOver={(event) => {
                event.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
            >

              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,application/pdf"
                onChange={handleFileChange}
                hidden
              />

              <div className="upload-icon">
                <svg
                  width="34"
                  height="34"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M12 16V4" />
                  <path d="m7 9 5-5 5 5" />
                  <path d="M20 16.5v2A2.5 2.5 0 0 1 17.5 21h-11A2.5 2.5 0 0 1 4 18.5v-2" />
                </svg>
              </div>

              {file ? (
                <>
                  <h3>{file.name}</h3>
                  <p>{formatFileSize(file.size)} · PDF document</p>

                  <button
                    className="text-button"
                    type="button"
                    onClick={() => {
                      setFile(null);

                      if (fileInputRef.current) {
                        fileInputRef.current.value = "";
                      }
                    }}
                  >
                    Remove selected file
                  </button>
                </>
              ) : (
                <>
                  <h3>Drop your PDF here</h3>

                  <p>
                    or{" "}
                    <button
                      className="text-button"
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                    >
                      browse files
                    </button>{" "}
                    from your computer
                  </p>

                  <span className="upload-hint">
                    PDF files only
                  </span>
                </>
              )}

              <button
                className="upload-button"
                type="button"
                disabled={!file || uploading}
                onClick={handleUpload}
              >
                {uploading ? (
                  <>
                    <span className="spinner" />
                    Processing document...
                  </>
                ) : (
                  <>
                    Upload document <span>↗</span>
                  </>
                )}
              </button>

            </div>

            {message && (
              <div className="notice success">
                <span>✓</span> {message}
              </div>
            )}

            {error && (
              <div className="notice error">
                <span>!</span> {error}
              </div>
            )}

          </section>

          <section
            className="documents-section"
            id="documents-section"
          >

            <div className="section-heading">

              <div>
                <h2>Your documents</h2>
                <p>Manage files stored in your knowledge base.</p>
              </div>

              <button
                className="refresh-button"
                type="button"
                onClick={loadDocuments}
              >
                ↻ Refresh
              </button>

            </div>

            <div className="document-table">

              <div className="table-header">
                <span>DOCUMENT</span>
                <span>CHUNKS</span>
                <span>STATUS</span>
                <span>ACTION</span>
              </div>

              {loading ? (
                <div className="table-state">
                  Loading documents...
                </div>
              ) : documents.length === 0 ? (
                <div className="empty-state">
                  <div className="empty-icon">▤</div>
                  <h3>No documents yet</h3>
                  <p>Upload your first PDF to get started.</p>
                </div>
              ) : (
                documents.map((doc) => (
                  <div
                    className="document-row"
                    key={doc.document_id}
                  >

                    <div className="document-info">
                      <div className="pdf-icon">PDF</div>

                      <div className="document-name">
                        <strong>{doc.filename}</strong>

                        <span>
                          {doc.document_id.slice(0, 8)}...
                        </span>
                      </div>
                    </div>

                    <span className="chunk-count">
                      {doc.total_chunks}
                    </span>

                    <span
                      className="indexed-badge"
                      title={doc.error || ""}
                    >
                      <span className="status-dot" />

                      {doc.status === "processing"
                        ? "Processing"
                        : doc.status === "failed"
                          ? "Failed"
                          : "Indexed"}
                    </span>

                    <button
                      className="delete-button"
                      type="button"
                      disabled={deletingId === doc.document_id}
                      onClick={() =>
                        handleDelete(doc.document_id, doc.filename)
                      }
                    >
                      {deletingId === doc.document_id
                        ? "Deleting..."
                        : "Delete"}
                    </button>

                  </div>
                ))
              )}

            </div>
          </section>

          <footer className="dashboard-footer">
            <span>Built for intelligent document workflows</span>
            <span>Powered by FastAPI · ChromaDB · Groq</span>
          </footer>

        </div>

      <Chat documents={documents} />

      </main>
    </div>
  );
}

export default App;
