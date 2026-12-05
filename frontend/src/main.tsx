// WORKAROUND: see ADR-0023
if (import.meta.env.DEV) {
  import("react-grab");
}

import { createRoot } from "react-dom/client";
import App from "./App.tsx";
import "./index.css";

createRoot(document.getElementById("root")!).render(<App />);
