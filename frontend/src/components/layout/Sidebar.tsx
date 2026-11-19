import { NavLink } from "react-router-dom";
import {
  Activity,
  Bell,
  Bot,
  Flag,
  LayoutDashboard,
  Map,
  MapPinned,
  Shield,
  Wind,
  AlertTriangle,
} from "lucide-react";
import { cn } from "@/utils/cn";
import { useAuth } from "@/contexts/AuthContext";

const links = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/map", label: "Map", icon: Map },
  { to: "/air-quality", label: "Air Quality", icon: Wind },
  { to: "/hazards", label: "Hazards", icon: AlertTriangle },
  { to: "/watchpoints", label: "Watchpoints", icon: MapPinned },
  { to: "/notifications", label: "Notifications", icon: Bell },
  { to: "/reports", label: "Reports", icon: Flag },
  { to: "/assistant", label: "EcoSense AI", icon: Bot },
];

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { user } = useAuth();
  return (
    <aside className="flex h-full w-64 flex-col border-r border-[var(--line)] bg-[var(--surface)]">
      <div className="border-b border-[var(--line)] px-5 py-5">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--brand-dark)] text-white">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold text-[var(--ink)]">EcoSense</p>
            <p className="text-[11px] text-[var(--muted)]">Hazards & Air Quality</p>
          </div>
        </div>
      </div>
      <nav className="flex-1 space-y-1 p-3">
        {links.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={onNavigate}
            className={({ isActive }) =>
              cn(
                "focus-ring flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition",
                isActive
                  ? "bg-emerald-50 text-[var(--brand-dark)] dark:bg-emerald-950/40 dark:text-emerald-300"
                  : "text-[var(--muted)] hover:bg-slate-50 hover:text-[var(--ink)] dark:hover:bg-slate-900",
              )
            }
          >
            <Icon className="h-4 w-4" />
            {label}
          </NavLink>
        ))}
        {user?.role === "admin" || user?.role === "moderator" ? (
          <NavLink
            to="/admin"
            onClick={onNavigate}
            className={({ isActive }) =>
              cn(
                "focus-ring flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition",
                isActive
                  ? "bg-emerald-50 text-[var(--brand-dark)] dark:bg-emerald-950/40 dark:text-emerald-300"
                  : "text-[var(--muted)] hover:bg-slate-50 hover:text-[var(--ink)] dark:hover:bg-slate-900",
              )
            }
          >
            <Shield className="h-4 w-4" />
            Admin
          </NavLink>
        ) : null}
      </nav>
    </aside>
  );
}
