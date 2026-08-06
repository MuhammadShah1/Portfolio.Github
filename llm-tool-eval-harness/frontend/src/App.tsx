import { NavLink, Route, Routes } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "./api/client";
import RunsListPage from "./pages/RunsListPage";
import RunDetailPage from "./pages/RunDetailPage";
import PlaygroundPage from "./pages/PlaygroundPage";

export default function App() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.health });

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-title">
          <span className="brand">LLM Tool-Use Eval Harness</span>
          {health.data && (
            <span className={`mode-pill mode-${health.data.provider_mode}`}>
              provider: {health.data.provider_mode}
            </span>
          )}
        </div>
        <nav>
          <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
            Eval Runs
          </NavLink>
          <NavLink to="/playground" className={({ isActive }) => (isActive ? "active" : "")}>
            Playground
          </NavLink>
        </nav>
      </header>
      <main className="content">
        <Routes>
          <Route path="/" element={<RunsListPage />} />
          <Route path="/runs/:id" element={<RunDetailPage />} />
          <Route path="/playground" element={<PlaygroundPage />} />
        </Routes>
      </main>
    </div>
  );
}
