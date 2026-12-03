import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";
import "./flow.css";
import "./playbook.css";

const root = document.getElementById("root");
if (!root) throw new Error("Missing application root");
createRoot(root).render(<App />);
