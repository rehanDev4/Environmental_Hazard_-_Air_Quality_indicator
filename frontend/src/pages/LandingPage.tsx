import { Link } from "react-router-dom";
import { Activity, Map, Shield, Wind } from "lucide-react";

export function LandingPage() {
  return (
    <div className="min-h-screen bg-[var(--bg)]">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--brand-dark)] text-white">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <p className="font-bold text-[var(--ink)]">EcoSense</p>
            <p className="text-xs text-[var(--muted)]">Environmental Hazards & Air Quality Tracker</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Link to="/login" className="rounded-lg px-3 py-2 text-sm font-medium text-[var(--ink)]">
            Sign in
          </Link>
          <Link to="/dashboard" className="rounded-lg bg-[var(--brand)] px-4 py-2 text-sm font-semibold text-white">
            Open platform
          </Link>
        </div>
      </header>

      <section className="relative overflow-hidden border-b border-[var(--line)]">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_20%_20%,rgba(34,197,94,0.18),transparent_40%),radial-gradient(circle_at_80%_0%,rgba(20,83,45,0.25),transparent_35%),linear-gradient(180deg,#f8fafc,transparent)] dark:bg-[radial-gradient(circle_at_20%_20%,rgba(34,197,94,0.12),transparent_40%),linear-gradient(180deg,#0b1220,transparent)]" />
        <div className="relative mx-auto grid max-w-6xl gap-10 px-6 py-16 md:grid-cols-[1.1fr_0.9fr] md:py-24">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-[var(--brand)]">Pakistan · Punjab · Global</p>
            <h1 className="mt-4 text-4xl font-extrabold tracking-tight text-[var(--ink)] md:text-6xl">
              EcoSense
            </h1>
            <p className="mt-4 max-w-xl text-lg text-[var(--muted)]">
              Monitor air quality across four international standards, explore hazards on interactive maps, and ask
              EcoSense AI for grounded environmental context.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/dashboard" className="rounded-xl bg-[var(--brand-dark)] px-5 py-3 text-sm font-semibold text-white">
                Launch dashboard
              </Link>
              <Link to="/map" className="rounded-xl border border-[var(--line)] bg-[var(--surface)] px-5 py-3 text-sm font-semibold">
                Explore map
              </Link>
            </div>
          </div>
          <div className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-6 shadow-sm">
            <p className="text-xs font-semibold uppercase tracking-wide text-[var(--muted)]">Platform capabilities</p>
            <ul className="mt-4 space-y-4">
              {[
                { icon: Wind, title: "Multi-standard AQI", text: "US EPA 2024, EEA, Punjab PEQS, India CPCB" },
                { icon: Map, title: "GIS explorer", text: "Leaflet stations, hazards, and citizen reports" },
                { icon: Shield, title: "Watchpoints & alerts", text: "Location thresholds with in-app notifications" },
              ].map(({ icon: Icon, title, text }) => (
                <li key={title} className="flex gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-[var(--brand-dark)] dark:bg-emerald-950/40">
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="font-semibold text-[var(--ink)]">{title}</p>
                    <p className="text-sm text-[var(--muted)]">{text}</p>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-2xl font-bold">How the platform works</h2>
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          {[
            ["Ingest", "OpenAQ, OpenWeather, USGS, NASA EONET/FIRMS via backend workers."],
            ["Calculate", "Normalized pollutants feed four independent AQI engines."],
            ["Explain", "EcoSense AI answers using retrieved app data and timestamps."],
          ].map(([title, text]) => (
            <div key={title} className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
              <p className="font-semibold">{title}</p>
              <p className="mt-2 text-sm text-[var(--muted)]">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-[var(--line)] px-6 py-8 text-center text-sm text-[var(--muted)]">
        Data sources: OpenAQ, OpenWeather, USGS, NASA EONET, NASA FIRMS, OpenStreetMap. Always attribute providers.
        Demonstration mode labels seed data clearly when API keys are missing.
      </footer>
    </div>
  );
}
