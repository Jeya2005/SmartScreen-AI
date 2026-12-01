import { useEffect, useState } from 'react';
import { Card, CardHeader, CardContent } from '../ui/Card';
import { Chip } from '../ui/Chip';
import { Button } from '../ui/Button';
import { apiClient } from '../../api/client';
import type { HealthResponse, AppConfig } from '../../types';

export const ModelSettingsCard = () => {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [reloading, setReloading] = useState(false);

  const fetchData = async () => {
    try {
      const [healthData, configData] = await Promise.all([
        apiClient.healthCheck(),
        apiClient.getConfig(),
      ]);
      setHealth(healthData);
      setConfig(configData);
    } catch (err) {
      console.error('Failed to load model settings:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleReload = async () => {
    if (reloading) return;
    setReloading(true);
    try {
      const result = await apiClient.reloadModel();
      if (result.success) {
        setTimeout(fetchData, 1000);
      }
    } catch (err) {
      console.error('Model reload failed:', err);
    } finally {
      setReloading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  if (isLoading) {
    return (
      <Card padding="lg" className="animate-pulse">
        <CardHeader>
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-primary/10 flex items-center justify-center">
              <span className="material-symbols-outlined text-primary text-[18px]">settings</span>
            </div>
            <h2 className="font-headline-sm text-headline-sm text-on-surface font-semibold">Model & Inference</h2>
          </div>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="h-8 bg-surface-container-high rounded w-3/4" />
            <div className="h-6 bg-surface-container-high rounded w-1/2" />
            <div className="h-6 bg-surface-container-high rounded w-1/3" />
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card padding="lg">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-primary/10 flex items-center justify-center">
              <span className="material-symbols-outlined text-primary text-[18px]">settings</span>
            </div>
            <h2 className="font-headline-sm text-headline-sm text-on-surface font-semibold">Model & Inference</h2>
          </div>
          <Button
            variant="primary"
            size="sm"
            onClick={handleReload}
            disabled={reloading || !health?.artifacts_exist}
            isLoading={reloading}
            leftIcon={<span className="material-symbols-outlined text-[18px]">refresh</span>}
          >
            Reload Model
          </Button>
        </div>
      </CardHeader>
      <CardContent>
          <div className="space-y-4">
            <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
              <div className="flex items-center gap-2 mb-2">
                <span className="material-symbols-outlined text-on-surface-variant text-[16px]">settings</span>
                <span className="font-label-sm text-label-sm text-on-surface-variant">Model Configuration</span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <p className="font-label-sm text-label-sm text-on-surface-variant mb-1">SBERT Model</p>
                  <p className="font-mono text-sm text-on-surface font-medium">{config?.model?.sbert_model || 'Not reported by backend'}</p>
                </div>
                <div>
                  <p className="font-label-sm text-label-sm text-on-surface-variant mb-1">Confidence Threshold</p>
                  <p className="font-mono text-sm text-on-surface font-medium">{config?.model?.confidence_threshold !== undefined ? `${config.model.confidence_threshold}%` : 'Not reported'}</p>
                </div>
                <div>
                  <p className="font-label-sm text-label-sm text-on-surface-variant mb-1">Artifacts Directory</p>
                  <p className="font-mono text-sm text-on-surface font-medium truncate">{config?.model?.artifacts_dir || 'Not reported'}</p>
                </div>
              </div>
            </div>

            <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
              <div className="flex items-center gap-2 mb-2">
                <span className="material-symbols-outlined text-on-surface-variant text-[16px]">memory</span>
                <span className="font-label-sm text-label-sm text-on-surface-variant">Model Status</span>
              </div>
              <div className="flex items-center gap-3 flex-wrap">
                <Chip
                  variant={(health?.model_ready ?? health?.model_loaded) ? 'success' : 'error'}
                  icon={<span className="material-symbols-outlined text-[12px] mr-1">{(health?.model_ready ?? health?.model_loaded) ? 'check_circle' : 'error'}</span>}
                >
                  {(health?.model_ready ?? health?.model_loaded) ? 'Model Ready' : 'Model Not Ready'}
                </Chip>
                <Chip
                  variant={health?.artifacts_exist ? 'success' : 'error'}
                  icon={<span className="material-symbols-outlined text-[12px] mr-1">{health?.artifacts_exist ? 'check_circle' : 'error'}</span>}
                >
                  {health?.artifacts_exist ? 'Artifacts Ready' : 'Artifacts Missing'}
                </Chip>
              </div>
            </div>

            <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
              <div className="flex items-center gap-2 mb-2">
                <span className="material-symbols-outlined text-on-surface-variant text-[16px]">developer_board</span>
                <span className="font-label-sm text-label-sm text-on-surface-variant">Runtime Device</span>
              </div>
              <div className="flex items-center gap-2">
                <Chip variant="primary" icon={<span className="material-symbols-outlined text-[12px] mr-1">developer_board</span>}>
                  {health?.device ? health.device.toUpperCase() : 'Unknown'}
                </Chip>
                <span className="text-on-surface-variant text-sm">({health?.message})</span>
              </div>
            </div>
          </div>
        </CardContent>
    </Card>
  );
};