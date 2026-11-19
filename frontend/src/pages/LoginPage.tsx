import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("demo@eh-aqi.local");
  const [password, setPassword] = useState("Demo1234!");
  const [error, setError] = useState("");

  if (user) return <Navigate to="/dashboard" replace />;

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err: any) {
      setError(err.message || "Login failed");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--bg)] px-4">
      <form onSubmit={onSubmit} className="w-full max-w-md rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-6 shadow-sm">
        <h1 className="text-2xl font-bold">Sign in</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Demo user: demo@eh-aqi.local / Demo1234!</p>
        {error ? <p className="mt-3 text-sm text-red-600">{error}</p> : null}
        <label className="mt-4 block text-sm">
          Email
          <input className="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="mt-3 block text-sm">
          Password
          <input
            type="password"
            className="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        <button type="submit" className="mt-5 w-full rounded-lg bg-[var(--brand)] py-2.5 text-sm font-semibold text-white">
          Sign in
        </button>
        <p className="mt-4 text-center text-sm text-[var(--muted)]">
          No account? <Link to="/register" className="font-semibold text-[var(--brand)]">Register</Link>
        </p>
      </form>
    </div>
  );
}
