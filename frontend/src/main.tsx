import { createRoot } from "react-dom/client";
import { useState } from "react";
import { Header } from "./Header";
import { Upload } from "./Upload";
import { Results } from "./Results";
import { Icon } from "./Icons";
import type { Plan } from "./api";
import "./style.css";
function App() {
  const [plan, setPlan] = useState<Plan | null>(null),
    [sample, setSample] = useState(false);
  return (
    <div className="shell">
      <Header results={!!plan} />
      {plan ? (
        <Results plan={plan} sample={sample} back={() => setPlan(null)} />
      ) : (
        <Upload
          done={(p, s) => {
            setSample(s);
            setPlan(p);
            window.scrollTo(0, 0);
          }}
        />
      )}
      <footer>
        <Icon name="lock" size={14} /> Local processing{" "}
        <span>Independent student project</span>
      </footer>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
