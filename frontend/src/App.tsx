import { Routes, Route, Navigate } from 'react-router-dom';
import { AppShell } from './components/layout';
import { BatchScreeningPage } from './components/batch-screening';
import { SingleScreeningPage } from './components/single-screening';
import { DashboardPage } from './components/dashboard';
import { SettingsPage } from './components/settings';
import { AuthGate } from './pages/auth/AuthGate';

function App() {
  return (
    <AuthGate>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route
          path="/dashboard"
          element={
            <AppShell>
              <DashboardPage />
            </AppShell>
          }
        />
        <Route
          path="/batch-screen"
          element={
            <AppShell>
              <BatchScreeningPage />
            </AppShell>
          }
        />
        <Route
          path="/single-screen"
          element={
            <AppShell>
              <SingleScreeningPage />
            </AppShell>
          }
        />
        <Route
          path="/settings"
          element={
            <AppShell>
              <SettingsPage />
            </AppShell>
          }
        />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </AuthGate>
  );
}

export default App;