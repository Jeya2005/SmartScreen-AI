import { useEffect, useState } from 'react';
import { apiClient } from '../../api/client';
import { Card, CardHeader, CardContent } from '../ui/Card';
import { Button } from '../ui/Button';

interface RetentionInfo {
  retention_days: number;
  automatic_cleanup: boolean;
  records: number;
}

export function DataPrivacyCard() {
  const [info, setInfo] = useState<RetentionInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = async () => {
    setLoading(true);
    setError(null);
    try {
      setInfo(await apiClient.getHistoryRetention());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load history-retention settings.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void refresh(); }, []);

  const handleDelete = async () => {
    const confirmed = window.confirm('Delete all screening history stored by SmartScreen AI? This cannot be undone.');
    if (!confirmed || deleting) return;
    setDeleting(true);
    setError(null);
    setMessage(null);
    try {
      const result = await apiClient.deleteHistory();
      setMessage(`${result.deleted} history record(s) deleted.`);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'History could not be deleted.');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <Card padding="lg">
      <CardHeader>
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary/10">
            <span className="material-symbols-outlined text-[18px] text-primary">shield_lock</span>
          </div>
          <h2 className="font-headline-sm text-headline-sm font-semibold text-on-surface">Candidate Data & Privacy</h2>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {loading ? (
            <p className="text-sm text-on-surface-variant">Loading retention settings…</p>
          ) : info ? (
            <div className="rounded-xl border border-outline-variant/50 bg-surface-container-lowest/50 p-4">
              <p className="text-sm font-medium text-on-surface">Screening history retention</p>
              <p className="mt-1 text-sm text-on-surface-variant">
                {info.automatic_cleanup
                  ? `Records older than ${info.retention_days} days are automatically removed when a screening is saved or history is accessed.`
                  : 'Automatic age-based cleanup is disabled.'}
              </p>
              <p className="mt-2 text-xs text-on-surface-variant">Current stored records: {info.records}</p>
            </div>
          ) : null}
          <p className="text-xs text-on-surface-variant">Clear history removes entries from the local screening_history.json application store. It does not securely erase backups, original resumes or copies retained by external providers.</p>
          {message && <p role="status" className="text-sm text-green-600">{message}</p>}
          {error && <p role="alert" className="text-sm text-red-500">{error}</p>}
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" size="sm" onClick={() => { void refresh(); }} disabled={loading}>Refresh</Button>
            <Button variant="secondary" size="sm" onClick={() => { void handleDelete(); }} disabled={deleting || loading || (info?.records ?? 0) === 0} isLoading={deleting}>Delete all screening history</Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
