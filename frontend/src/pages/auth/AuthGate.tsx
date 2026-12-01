import { AuthProvider, useAuth } from '../../auth/AuthContext';
import type { ReactNode } from 'react';
import { LoginPage } from './LoginPage';

function AuthenticatedContent({ children }: { children: ReactNode }) {
  const { status, error, retry } = useAuth();

  if (status === 'loading') {
    return <div className="min-h-screen bg-background flex items-center justify-center text-on-surface-variant">Checking local session…</div>;
  }
  if (status === 'unconfigured') {
    return (
      <main className="min-h-screen bg-background flex items-center justify-center px-4 py-10">
        <section className="w-full max-w-xl rounded-2xl border border-outline-variant bg-surface-container p-7 text-on-surface">
          <h1 className="text-xl font-bold">Local recruiter account not configured</h1>
          <p className="mt-2 text-sm text-on-surface-variant">Create the local account once from the project root, then restart the API:</p>
          <pre className="mt-4 overflow-x-auto rounded-lg bg-surface p-3 text-sm">python -m scripts.setup_local_auth</pre>
          <p className="mt-3 text-xs text-on-surface-variant">The setup command stores a PBKDF2 password hash, not the plain-text password. Keep configs/local_auth.json private and out of Git.</p>
          <button onClick={retry} className="mt-5 rounded-lg bg-primary px-4 py-2 font-semibold text-on-primary">Check again</button>
        </section>
      </main>
    );
  }
  if (status === 'unavailable') {
    return (
      <main className="min-h-screen bg-background flex items-center justify-center px-4">
        <section className="max-w-md rounded-xl border border-outline-variant bg-surface-container p-6 text-center">
          <h1 className="font-bold text-on-surface">Backend unavailable</h1>
          <p className="mt-2 text-sm text-on-surface-variant">{error || 'The API could not be reached.'}</p>
          <button onClick={retry} className="mt-4 rounded-lg bg-primary px-4 py-2 font-semibold text-on-primary">Retry</button>
        </section>
      </main>
    );
  }
  if (status === 'unauthenticated') return <LoginPage />;
  return <>{children}</>;
}

export function AuthGate({ children }: { children: ReactNode }) {
  return <AuthProvider><AuthenticatedContent>{children}</AuthenticatedContent></AuthProvider>;
}
