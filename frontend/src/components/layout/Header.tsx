import { Link } from "react-router-dom";
import { Menu, Moon, Sun } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { useTheme } from "@/contexts/ThemeContext";
import { AqiStandardSwitcher } from "@/components/shared/AqiStandardSwitcher";

export function Header({ onMenu }: { onMenu?: () => void }) {
  const { theme, toggle } = useTheme();
  const { user, logout } = useAuth();

  return (
    <header className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-[var(--line)] bg-[var(--surface)]/90 px-4 py-3 backdrop-blur md:px-6">
      <div className="flex items-center gap-3">
        <button type="button" className="focus-ring rounded-lg p-2 md:hidden" onClick={onMenu} aria-label="Open menu">
          <Menu className="h-5 w-5" />
        </button>
        <div className="hidden lg:block">
          <AqiStandardSwitcher />
        </div>
      </div>
      <div className="flex items-center gap-2">
        <button type="button" onClick={toggle} className="focus-ring rounded-lg border border-[var(--line)] p-2" aria-label="Toggle theme">
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
        {user ? (
          <>
            <span className="hidden text-sm text-[var(--muted)] sm:inline">{user.full_name}</span>
            <button
              type="button"
              onClick={logout}
              className="focus-ring rounded-lg border border-[var(--line)] px-3 py-1.5 text-sm font-medium"
            >
              Logout
            </button>
          </>
        ) : (
          <Link to="/login" className="focus-ring rounded-lg bg-[var(--brand)] px-3 py-1.5 text-sm font-semibold text-white">
            Sign in
          </Link>
        )}
      </div>
    </header>
  );
}
