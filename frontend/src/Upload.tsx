import { useRef, useState } from "react";
import { Icon } from "./Icons";
import { getPlan, type Plan } from "./api";
const steps = [
  [
    "file",
    "Upload your degree audit",
    "Use your Titan Degree Audit (TDA) PDF from the student portal.",
  ],
  [
    "sliders",
    "Explore your recommendations",
    "See eligible courses grouped by the requirements you still need.",
  ],
  [
    "list",
    "Build your semester",
    "Select courses and see your planned units update as you go.",
  ],
];
export function Upload({ done }: { done: (p: Plan, sample: boolean) => void }) {
  const picker = useRef<HTMLInputElement>(null),
    busy = useRef(false);
  const [loading, setLoading] = useState(""),
    [error, setError] = useState(""),
    [drag, setDrag] = useState(false);
  async function run(file?: File) {
    if (busy.current) return;
    setError("");
    if (
      file &&
      (!file.name.toLowerCase().endsWith(".pdf") ||
        file.size > 16 * 1024 * 1024)
    ) {
      setError("Choose a PDF file up to 16 MB.");
      return;
    }
    busy.current = true;
    setLoading(
      file ? "Uploading your TDA PDF…" : "Opening the sample audit…",
    );
    try {
      done(await getPlan(file, setLoading), !file);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Please try again.");
    } finally {
      busy.current = false;
      setLoading("");
    }
  }
  return (
    <main className="landing">
      <section className="guide panel">
        <span className="eyebrow">
          <i /> Getting started
        </span>
        <h2>
          Plan your next
          <br />
          <em>semester.</em>
        </h2>
        <div className="steps">
          {steps.map(([icon, title, body]) => (
            <div className="step" key={title}>
              <span className="tile">
                <Icon name={icon} />
              </span>
              <div>
                <h3>{title}</h3>
                <p>{body}</p>
              </div>
            </div>
          ))}
        </div>
      </section>
      <section className="upload panel">
        <span className="eyebrow">
          <i /> Degree audit
        </span>
        <h2>Upload your TDA</h2>
        <p>Start with a PDF copy of your Titan Degree Audit.</p>
        <div
          className={"drop " + (drag ? "drag" : "")}
          onDragOver={(e) => {
            e.preventDefault();
            setDrag(true);
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDrag(false);
            if (e.dataTransfer.files[0]) run(e.dataTransfer.files[0]);
          }}
        >
          <span className="uploadIcon">
            <Icon name="upload" size={28} />
          </span>
          <strong>Drop your PDF here</strong>
          <small>PDF format · Up to 16 MB</small>
          <button
            className="primary"
            disabled={!!loading}
            onClick={() => picker.current?.click()}
          >
            <Icon name="file" size={17} /> Choose PDF
          </button>
          <input
            hidden
            ref={picker}
            type="file"
            accept=".pdf,application/pdf"
            onChange={(e) => {
              if (e.target.files?.[0]) run(e.target.files[0]);
              e.target.value = "";
            }}
          />
        </div>
        <div className="controls">
          <button
            disabled={!!loading}
            className="linkbtn"
            onClick={() => run()}
          >
            Try sample audit <Icon name="arrow" size={16} />
          </button>
        </div>
        <div role="status">
          {loading && (
            <p className="status loading-status">
              <span className="loading-spinner" aria-hidden="true" />
              {loading}
            </p>
          )}
          {error && <p className="status">{error}</p>}
        </div>
      </section>
    </main>
  );
}
