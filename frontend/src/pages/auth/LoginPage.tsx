import { useState, type FormEvent } from 'react';
import { useAuth } from '../../auth/AuthContext';

export function LoginPage() {
  const { login, error: contextError } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      await login(username.trim(), password);
      setPassword('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed. Check your credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen bg-background flex items-center justify-center px-4 py-10">
      <section className="w-full max-w-md rounded-2xl border border-outline-variant bg-surface-container p-7 shadow-xl">
        <div className="mb-7 text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-primary text-on-primary font-bold text-xl">S</div>
          <h1 className="text-2xl font-bold text-on-surface">SmartScreen AI</h1>
          <p className="mt-2 text-sm text-on-surface-variant">Sign in to your local recruiter workspace</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <label className="block text-sm font-medium text-on-surface">
            Username
            <input
              autoComplete="username"
              required
              maxLength={64}
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              className="mt-1.5 w-full rounded-lg border border-outline-variant bg-surface px-3 py-2.5 text-on-surface outline-none focus:border-primary"
            />
          </label>
          <label className="block text-sm font-medium text-on-surface">
            Password
            <input
              type="password"
              autoComplete="current-password"
              required
              maxLength={256}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="mt-1.5 w-full rounded-lg border border-outline-variant bg-surface px-3 py-2.5 text-on-surface outline-none focus:border-primary"
            />
          </label>
          {(error || contextError) && <p role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-500">{error || contextError}</p>}
          <button
            type="submit"
            disabled={submitting || !username.trim() || !password}
            className="w-full rounded-lg bg-primary px-4 py-3 font-semibold text-on-primary transition-opacity disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
        <p className="mt-6 text-center text-xs text-on-surface-variant">Local single-recruiter demonstration · localhost only</p>
      </section>
    </main>
  );
}
