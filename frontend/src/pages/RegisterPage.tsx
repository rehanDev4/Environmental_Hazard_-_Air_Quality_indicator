import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";

export function RegisterPage() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  if (user) return <Navigate to="/dashboard" replace />;

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await register(email, password, fullName);
      navigate("/dashboard");
    } catch (err: any) {
      setError(err.message || "Registration failed");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--bg)] px-4">
      <form onSubmit={onSubmit} className="w-full max-w-md rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-6">
        <h1 className="text-2xl font-bold">Create account</h1>
        {error ? <p className="mt-3 text-sm text-red-600">{error}</p> : null}
        <label className="mt-4 block text-sm">
          Full name
          <input required className="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2" value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </label>
        <label className="mt-3 block text-sm">
          Email
          <input required type="email" className="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="mt-3 block text-sm">
          Password
          <input required minLength={8} type="password" className="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2" value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        <button type="submit" className="mt-5 w-full rounded-lg bg-[var(--brand)] py-2.5 text-sm font-semibold text-white">
          Register
        </button>
        <p className="mt-4 text-center text-sm text-[var(--muted)]">
          Already registered? <Link to="/login" className="font-semibold text-[var(--brand)]">Sign in</Link>
        </p>
      </form>
    </div>
  );
}
