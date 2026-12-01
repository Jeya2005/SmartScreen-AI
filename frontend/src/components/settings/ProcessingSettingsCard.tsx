import { useEffect, useState } from 'react';
import { Card, CardHeader, CardContent } from '../ui/Card';
import { apiClient } from '../../api/client';
import type { UploadCapabilities } from '../../types';

const formatBytes = (bytes: number) => {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(0)} MB`;
  if (bytes >= 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${bytes} B`;
};

export const ProcessingSettingsCard = () => {
  const [capabilities, setCapabilities] = useState<UploadCapabilities | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let active = true;
    apiClient.getCapabilities().then((data) => { if (active) setCapabilities(data); })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : 'Upload capabilities unavailable'); });
    return () => { active = false; };
  }, []);

  return (
    <Card padding="lg">
      <CardHeader><div className="flex items-center gap-2"><div className="w-7 h-7 rounded-lg bg-tertiary/10 flex items-center justify-center"><span className="material-symbols-outlined text-tertiary text-[18px]">tune</span></div><h2 className="font-headline-sm text-headline-sm text-on-surface font-semibold">Processing Limits</h2></div></CardHeader>
      <CardContent>
        {error && <p className="text-sm text-error mb-3" role="alert">{error}</p>}
        {!capabilities ? <p className="text-sm text-on-surface-variant">Loading upload capabilities from the backend…</p> : (
          <div className="space-y-4">
            <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
              <p className="font-label-sm text-on-surface-variant mb-3">Upload constraints (API-enforced)</p>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div><p className="text-xs text-on-surface-variant mb-1">Max file size</p><p className="font-mono text-lg text-on-surface font-semibold">{formatBytes(capabilities.max_file_size_bytes)}</p></div>
                <div><p className="text-xs text-on-surface-variant mb-1">Max batch files</p><p className="font-mono text-lg text-on-surface font-semibold">{capabilities.max_batch_files}</p></div>
                <div><p className="text-xs text-on-surface-variant mb-1">Allowed resume formats</p><p className="font-mono text-sm text-on-surface font-medium">{capabilities.allowed_extensions.join(', ')}</p></div>
                <div><p className="text-xs text-on-surface-variant mb-1">Max batch size</p><p className="font-mono text-lg text-on-surface font-semibold">{formatBytes(capabilities.max_batch_total_bytes)}</p></div>
                <div><p className="text-xs text-on-surface-variant mb-1">Max ZIP upload</p><p className="font-mono text-lg text-on-surface font-semibold">{formatBytes(capabilities.max_zip_bytes)}</p></div>
                <div><p className="text-xs text-on-surface-variant mb-1">ZIP extension</p><p className="font-mono text-lg text-on-surface font-semibold">{capabilities.zip_extension}</p></div>
              </div>
            </div>
            <p className="text-xs text-on-surface-variant">Processing and model hyperparameters are not shown here unless the backend provides verified runtime configuration. These upload limits are read from the same constants used by API validation.</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
