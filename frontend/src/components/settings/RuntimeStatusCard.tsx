import { useEffect, useState } from 'react';
import { Card, CardHeader, CardContent } from '../ui/Card';
import { Chip } from '../ui/Chip';
import { Button } from '../ui/Button';
import { apiClient } from '../../api/client';
import type { HealthResponse } from '../../types';

export const RuntimeStatusCard = () => {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchHealth = async () => {
    try {
      setError(null);
      const data = await apiClient.healthCheck();
      setHealth(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load runtime status');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchHealth();
  }, []);

  const getStatusChip = () => {
    if (!health) return <Chip variant="default">Unknown</Chip>;
    if (health.healthy && health.model_loaded && health.artifacts_exist) {
      return <Chip variant="success" icon={<span className="material-symbols-outlined text-[12px] mr-1">check_circle</span>}>Online</Chip>;
    }
    if (health.model_loaded && !health.artifacts_exist) {
      return <Chip variant="tertiary" icon={<span className="material-symbols-outlined text-[12px] mr-1">warning</span>}>Artifacts Missing</Chip>;
    }
    return <Chip variant="error" icon={<span className="material-symbols-outlined text-[12px] mr-1">error</span>}>Offline</Chip>;
  };

  return (
    <Card className="lg:col-span-2" padding="lg">
      <CardHeader>
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-primary/10 flex items-center justify-center">
            <span className="material-symbols-outlined text-primary text-[18px]">dns</span>
          </div>
          <h2 className="font-headline-sm text-headline-sm text-on-surface font-semibold">Runtime Status</h2>
        </div>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <svg className="animate-spin h-6 w-6 text-primary" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <span className="ml-3 text-on-surface-variant">Checking runtime...</span>
          </div>
        ) : error ? (
          <div className="bg-error/10 border border-error/30 rounded-xl p-4 text-center">
            <span className="material-symbols-outlined text-error text-3xl mb-2 block">error</span>
            <p className="text-error font-medium">Failed to load runtime status</p>
            <p className="text-on-surface-variant text-sm mt-1">{error}</p>
            <Button
              variant="primary"
              size="sm"
              onClick={fetchHealth}
              className="mt-4"
              leftIcon={<span className="material-symbols-outlined text-[16px]">refresh</span>}
            >
              Retry
            </Button>
          </div>
        ) : health ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
              <div className="flex items-center gap-2 mb-1">
                <span className="material-symbols-outlined text-on-surface-variant text-[16px]">cloud</span>
                <span className="font-label-sm text-label-sm text-on-surface-variant">Backend</span>
              </div>
              <div className="flex items-center gap-2">
                {getStatusChip()}
              </div>
            </div>
            <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
              <div className="flex items-center gap-2 mb-1">
                <span className="material-symbols-outlined text-on-surface-variant text-[16px]">memory</span>
                <span className="font-label-sm text-label-sm text-on-surface-variant">AI Model</span>
              </div>
              <div className="flex items-center gap-2">
                <Chip
                  variant={health.model_loaded ? 'success' : 'error'}
                  icon={<span className="material-symbols-outlined text-[12px] mr-1">{health.model_loaded ? 'check_circle' : 'error'}</span>}
                >
                  {health.model_loaded ? 'Loaded' : 'Not Loaded'}
                </Chip>
              </div>
            </div>
            <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
              <div className="flex items-center gap-2 mb-1">
                <span className="material-symbols-outlined text-on-surface-variant text-[16px]">folder</span>
                <span className="font-label-sm text-label-sm text-on-surface-variant">Artifacts</span>
              </div>
              <div className="flex items-center gap-2">
                <Chip
                  variant={health.artifacts_exist ? 'success' : 'error'}
                  icon={<span className="material-symbols-outlined text-[12px] mr-1">{health.artifacts_exist ? 'check_circle' : 'error'}</span>}
                >
                  {health.artifacts_exist ? 'Ready' : 'Missing'}
                </Chip>
              </div>
            </div>
            <div className="md:col-span-3 bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
              <div className="flex items-center gap-2 mb-2">
                <span className="material-symbols-outlined text-on-surface-variant text-[16px]">developer_board</span>
                <span className="font-label-sm text-label-sm text-on-surface-variant">Runtime Device</span>
              </div>
              <div className="flex items-center gap-2">
                <Chip variant="primary" icon={<span className="material-symbols-outlined text-[12px] mr-1">developer_board</span>}>
                  {health.device ? health.device.toUpperCase() : 'Unknown'}
                </Chip>
                <span className="text-on-surface-variant text-sm">({health.message})</span>
              </div>
            </div>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
};