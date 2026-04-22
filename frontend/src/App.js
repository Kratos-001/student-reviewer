import { useState } from "react";

const API = "http://localhost:8000";

// ── Score colour coding ────────────────────────────────────────────────────────
function scoreRowStyle(score) {
  if (score < 60)  return { backgroundColor: "#fef2f2", color: "#991b1b" };
  if (score <= 75) return { backgroundColor: "#fffbeb", color: "#92400e" };
  return {};
}

function scoreBadgeStyle(score) {
  if (score < 60)  return { ...s.badge, background: "#fee2e2", color: "#991b1b" };
  if (score <= 75) return { ...s.badge, background: "#fef3c7", color: "#92400e" };
  return { ...s.badge, background: "#dcfce7", color: "#166534" };
}

// ── GPA bar colour ─────────────────────────────────────────────────────────────
function gpaColor(gpa) {
  if (gpa < 2.0) return "#dc2626";
  if (gpa < 3.0) return "#f59e0b";
  return "#16a34a";
}

// ── Flatten nested grades dict → flat array for table ─────────────────────────
function flattenGrades(grades) {
  const rows = [];
  for (const subject in grades)
    for (const topic in grades[subject])
      rows.push({ subject, topic, score: grades[subject][topic] });
  return rows;
}

// ── Markdown parser for advice text ───────────────────────────────────────────
// Splits on "1. HEADING", "2. HEADING" etc., then renders **bold** and - bullets
function parseAdviceSections(text) {
  const sections = [];
  // Match lines that start with a digit and dot: "1. OVERALL PERFORMANCE"
  const headingRe = /^(\d+\.\s+.+)$/gm;
  const indices   = [];
  let match;

  while ((match = headingRe.exec(text)) !== null)
    indices.push({ heading: match[1].trim(), index: match.index + match[0].length });

  indices.forEach(({ heading, index }, i) => {
    const end  = i + 1 < indices.length ? indices[i + 1].index - indices[i + 1].heading.length - 1 : text.length;
    const body = text.slice(index, end).trim();
    sections.push({ heading, body });
  });

  return sections;
}

// Render a body string: handles **bold** inline and - bullet lines
function RichText({ text }) {
  const lines       = text.split("\n");
  const elements    = [];
  let bulletBuf     = [];
  let key           = 0;

  function flushBullets() {
    if (!bulletBuf.length) return;
    elements.push(
      <ul key={key++} style={s.ul}>
        {bulletBuf.map((b, i) => <li key={i} style={s.li}><InlineText text={b} /></li>)}
      </ul>
    );
    bulletBuf = [];
  }

  lines.forEach((raw) => {
    const line = raw.trim();
    if (!line) { flushBullets(); return; }
    if (line.startsWith("- ")) {
      bulletBuf.push(line.slice(2));
    } else {
      flushBullets();
      elements.push(<p key={key++} style={s.bodyP}><InlineText text={line} /></p>);
    }
  });
  flushBullets();
  return <>{elements}</>;
}

// Convert **bold** markers to <strong>
function InlineText({ text }) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return (
    <>
      {parts.map((p, i) =>
        p.startsWith("**") && p.endsWith("**")
          ? <strong key={i}>{p.slice(2, -2)}</strong>
          : p
      )}
    </>
  );
}

// ── Main App ──────────────────────────────────────────────────────────────────
export default function App() {
  const [query,   setQuery]   = useState("");
  const [loading, setLoading] = useState(false);
  const [result,  setResult]  = useState(null);
  const [error,   setError]   = useState("");

  async function handleSearch() {
    if (!query.trim()) return;
    setLoading(true);
    setResult(null);
    setError("");
    try {
      const res = await fetch(`${API}/query`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ query: query.trim() }),
      });

      // Non-200 responses (e.g. 500) may not be JSON — read as text first
      const text = await res.text();
      let data;
      try { data = JSON.parse(text); }
      catch { setError(`Server error (${res.status}). Check the backend terminal for details.`); return; }

      if (data.error) setError(data.error);
      else            setResult(data);
    } catch {
      setError("Cannot reach the server. Make sure the backend is running on port 8000.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={s.page}>
      <div style={s.container}>
        <h1 style={s.title}>Student Grade Assistant</h1>
        <p style={s.subtitle}>Ask anything about a student — info, performance, or advice.</p>

        {/* ── Search bar ── */}
        <div style={s.searchWrap}>
          <input
            style={s.input}
            placeholder='e.g. "tell me about john"  •  "calculate sara GPA"  •  "what should mike focus on?"'
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            disabled={loading}
          />
          <button style={s.btn} onClick={handleSearch} disabled={loading}>
            {loading ? "…" : "Search"}
          </button>
        </div>

        {/* ── Spinner ── */}
        {loading && (
          <div style={s.spinnerWrap}>
            <div style={s.spinner} />
            <p style={s.spinnerText}>Thinking…</p>
          </div>
        )}

        {/* ── Error ── */}
        {error && <div style={s.errorBox}>{error}</div>}

        {/* ── Result cards ── */}
        {result && !loading && (
          <div>
            {result.type === "student_info" && <StudentCard data={result} />}
            {(result.type === "calculation" || result.type === "advice") && <AnalysisCard data={result} />}
            {result.type === "advice" && <AdviceCard advice={result.advice} />}
          </div>
        )}
      </div>

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
        button:hover:not(:disabled) { background-color: #1d4ed8 !important; }
        button:disabled  { opacity: 0.55; cursor: not-allowed; }
        input:disabled   { background: #f1f5f9; }
        * { box-sizing: border-box; }
      `}</style>
    </div>
  );
}

// ── Student info card ─────────────────────────────────────────────────────────
function StudentCard({ data }) {
  const scores = flattenGrades(data.grades);
  return (
    <Card title="Student Info" icon="👤">
      <div style={s.infoRow}>
        <InfoChip label="Name"    value={data.student_name} />
        <InfoChip label="ID"      value={data.student_id} />
        <InfoChip label="Age"     value={data.age} />
        <InfoChip label="Grade"   value={`Grade ${data.grade_level}`} />
      </div>

      <p style={s.tableLabel}>Scores</p>
      <div style={s.tableWrap}>
        <table style={s.table}>
          <thead>
            <tr>
              <th style={s.th}>Subject</th>
              <th style={s.th}>Topic</th>
              <th style={{ ...s.th, textAlign: "center" }}>Score</th>
            </tr>
          </thead>
          <tbody>
            {scores.map((row, i) => (
              <tr key={i} style={scoreRowStyle(row.score)}>
                <td style={s.td}>{row.subject}</td>
                <td style={s.td}>{row.topic}</td>
                <td style={{ ...s.td, textAlign: "center" }}>
                  <span style={scoreBadgeStyle(row.score)}>{row.score}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div style={s.legend}>
        <span style={{ ...s.dot, background: "#fef2f2", border: "1px solid #fca5a5" }} /> Below 60 &nbsp;
        <span style={{ ...s.dot, background: "#fffbeb", border: "1px solid #fcd34d" }} /> 60–75 &nbsp;
        <span style={{ ...s.dot, background: "#dcfce7", border: "1px solid #86efac" }} /> Above 75
      </div>
    </Card>
  );
}

// ── Analysis card ─────────────────────────────────────────────────────────────
function AnalysisCard({ data }) {
  const color  = gpaColor(data.gpa);
  const pct    = Math.min((data.gpa / 4.0) * 100, 100).toFixed(1);

  return (
    <Card title="Performance Analysis" icon="📊">
      {/* GPA */}
      <p style={s.tableLabel}>Overall GPA</p>
      <div style={s.gpaWrap}>
        <span style={{ ...s.gpaNum, color }}>{data.gpa.toFixed(2)}</span>
        <span style={s.gpaMax}> / 4.0</span>
      </div>
      <div style={s.barTrack}>
        <div style={{ ...s.barFill, width: `${pct}%`, background: color }} />
      </div>

      {/* Subject averages */}
      <p style={{ ...s.tableLabel, marginTop: 24 }}>Subject Averages</p>
      <div style={s.tableWrap}>
        <table style={s.table}>
          <thead>
            <tr>
              <th style={s.th}>Subject</th>
              <th style={{ ...s.th, textAlign: "center" }}>Average</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(data.subject_averages)
              .sort((a, b) => a[1] - b[1])
              .map(([subject, avg]) => (
                <tr key={subject} style={scoreRowStyle(avg)}>
                  <td style={s.td}>{subject}</td>
                  <td style={{ ...s.td, textAlign: "center" }}>
                    <span style={scoreBadgeStyle(avg)}>{avg}</span>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>

      {/* Weak areas */}
      <div style={s.weakBox}>
        <p style={s.weakTitle}>⚠ Weakest Areas</p>
        <p style={s.weakLine}><strong>Subject:</strong> {data.weakest_subject}</p>
        <p style={s.weakLine}><strong>Topic:</strong> {data.weakest_topic} &mdash; score: {data.weakest_topic_score}</p>
      </div>
    </Card>
  );
}

// ── Advice card ───────────────────────────────────────────────────────────────
function AdviceCard({ advice }) {
  const sections = parseAdviceSections(advice);

  // If parsing found no numbered sections, render raw with inline markdown
  if (!sections.length) {
    return (
      <Card title="Study Advice" icon="💡">
        <RichText text={advice} />
      </Card>
    );
  }

  return (
    <Card title="Study Advice" icon="💡">
      {sections.map(({ heading, body }, i) => (
        <div key={i} style={s.adviceSection}>
          <p style={s.adviceHeading}>{heading}</p>
          <RichText text={body} />
        </div>
      ))}
    </Card>
  );
}

// ── Shared card wrapper ───────────────────────────────────────────────────────
function Card({ title, icon, children }) {
  return (
    <div style={s.card}>
      <div style={s.cardHeader}>
        <span style={s.cardIcon}>{icon}</span>
        <h2 style={s.cardTitle}>{title}</h2>
      </div>
      <div style={s.cardBody}>{children}</div>
    </div>
  );
}

// ── Info chip (name / ID / age / grade row) ───────────────────────────────────
function InfoChip({ label, value }) {
  return (
    <div style={s.chip}>
      <span style={s.chipLabel}>{label}</span>
      <span style={s.chipValue}>{value}</span>
    </div>
  );
}

// ── Styles ────────────────────────────────────────────────────────────────────
const s = {
  page:          { minHeight: "100vh", background: "#f1f5f9", padding: "40px 16px 80px" },
  container:     { maxWidth: 760, margin: "0 auto" },
  title:         { fontSize: 28, fontWeight: 800, color: "#0f172a", margin: "0 0 6px", fontFamily: "'Segoe UI', Arial, sans-serif" },
  subtitle:      { fontSize: 14, color: "#64748b", margin: "0 0 28px", fontFamily: "'Segoe UI', Arial, sans-serif" },

  // Search
  searchWrap:    { display: "flex", gap: 10, marginBottom: 24 },
  input:         { flex: 1, padding: "12px 16px", fontSize: 15, border: "1px solid #cbd5e1", borderRadius: 8, outline: "none", background: "#fff", fontFamily: "'Segoe UI', Arial, sans-serif", color: "#0f172a" },
  btn:           { padding: "12px 24px", fontSize: 15, fontWeight: 700, backgroundColor: "#2563eb", color: "#fff", border: "none", borderRadius: 8, cursor: "pointer", whiteSpace: "nowrap", fontFamily: "'Segoe UI', Arial, sans-serif" },

  // Spinner
  spinnerWrap:   { display: "flex", flexDirection: "column", alignItems: "center", padding: "48px 0", gap: 14 },
  spinner:       { width: 40, height: 40, border: "4px solid #e2e8f0", borderTop: "4px solid #2563eb", borderRadius: "50%", animation: "spin 0.8s linear infinite" },
  spinnerText:   { color: "#94a3b8", fontSize: 14, fontFamily: "'Segoe UI', Arial, sans-serif" },

  // Error
  errorBox:      { background: "#fef2f2", border: "1px solid #fca5a5", borderRadius: 8, padding: "14px 18px", color: "#dc2626", fontWeight: 500, marginBottom: 20, fontFamily: "'Segoe UI', Arial, sans-serif", fontSize: 14 },

  // Card
  card:          { background: "#fff", borderRadius: 12, boxShadow: "0 1px 3px rgba(0,0,0,0.08), 0 4px 16px rgba(0,0,0,0.05)", marginBottom: 20, overflow: "hidden" },
  cardHeader:    { display: "flex", alignItems: "center", gap: 10, padding: "18px 24px", borderBottom: "1px solid #f1f5f9" },
  cardIcon:      { fontSize: 20 },
  cardTitle:     { fontSize: 17, fontWeight: 700, color: "#0f172a", margin: 0, fontFamily: "'Segoe UI', Arial, sans-serif" },
  cardBody:      { padding: "20px 24px" },

  // Info chips row
  infoRow:       { display: "flex", flexWrap: "wrap", gap: 12, marginBottom: 24 },
  chip:          { background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 8, padding: "10px 16px", minWidth: 120 },
  chipLabel:     { display: "block", fontSize: 11, fontWeight: 600, color: "#94a3b8", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 3, fontFamily: "'Segoe UI', Arial, sans-serif" },
  chipValue:     { display: "block", fontSize: 15, fontWeight: 700, color: "#0f172a", fontFamily: "'Segoe UI', Arial, sans-serif" },

  // Table
  tableLabel:    { fontSize: 12, fontWeight: 700, color: "#94a3b8", textTransform: "uppercase", letterSpacing: "0.07em", margin: "0 0 10px", fontFamily: "'Segoe UI', Arial, sans-serif" },
  tableWrap:     { overflowX: "auto" },
  table:         { width: "100%", borderCollapse: "collapse", fontSize: 14, fontFamily: "'Segoe UI', Arial, sans-serif" },
  th:            { background: "#f8fafc", padding: "10px 14px", textAlign: "left", fontWeight: 600, color: "#475569", borderBottom: "2px solid #e2e8f0", fontSize: 13 },
  td:            { padding: "10px 14px", borderBottom: "1px solid #f1f5f9", color: "inherit" },
  badge:         { display: "inline-block", padding: "2px 10px", borderRadius: 20, fontWeight: 700, fontSize: 13 },

  // Legend
  legend:        { display: "flex", alignItems: "center", gap: 6, marginTop: 12, fontSize: 12, color: "#94a3b8", fontFamily: "'Segoe UI', Arial, sans-serif" },
  dot:           { display: "inline-block", width: 12, height: 12, borderRadius: 3 },

  // GPA
  gpaWrap:       { display: "flex", alignItems: "baseline", gap: 2, marginBottom: 8 },
  gpaNum:        { fontSize: 40, fontWeight: 800, fontFamily: "'Segoe UI', Arial, sans-serif" },
  gpaMax:        { fontSize: 18, color: "#94a3b8", fontFamily: "'Segoe UI', Arial, sans-serif" },
  barTrack:      { height: 10, background: "#f1f5f9", borderRadius: 99, overflow: "hidden", marginBottom: 8 },
  barFill:       { height: "100%", borderRadius: 99, transition: "width 0.4s ease" },

  // Weak areas
  weakBox:       { background: "#fff7ed", border: "1px solid #fed7aa", borderRadius: 8, padding: "14px 16px", marginTop: 20 },
  weakTitle:     { fontSize: 13, fontWeight: 700, color: "#c2410c", margin: "0 0 8px", fontFamily: "'Segoe UI', Arial, sans-serif" },
  weakLine:      { fontSize: 14, color: "#9a3412", margin: "0 0 4px", fontFamily: "'Segoe UI', Arial, sans-serif" },

  // Advice sections
  adviceSection: { marginBottom: 20, paddingBottom: 20, borderBottom: "1px solid #f1f5f9" },
  adviceHeading: { fontSize: 15, fontWeight: 700, color: "#1e40af", margin: "0 0 10px", fontFamily: "'Segoe UI', Arial, sans-serif" },
  bodyP:         { fontSize: 14, color: "#334155", lineHeight: 1.75, margin: "0 0 8px", fontFamily: "'Segoe UI', Arial, sans-serif" },
  ul:            { margin: "0 0 8px", paddingLeft: 20 },
  li:            { fontSize: 14, color: "#334155", lineHeight: 1.75, marginBottom: 4, fontFamily: "'Segoe UI', Arial, sans-serif" },
};
