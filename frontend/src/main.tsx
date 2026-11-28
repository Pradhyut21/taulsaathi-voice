import { createRoot } from "react-dom/client";
import "@fontsource-variable/inter";
import "@fontsource/noto-sans-kannada/400.css";
import "@fontsource/noto-sans-devanagari/400.css";
import App from "./App";
import "./styles.css";

createRoot(document.getElementById("root")!).render(<App />);
