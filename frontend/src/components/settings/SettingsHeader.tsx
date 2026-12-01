import { clsx } from 'clsx';

export interface SettingsHeaderProps {
  className?: string;
}

export const SettingsHeader = ({ className }: SettingsHeaderProps) => {
  return (
    <div className={clsx('flex flex-col gap-1', className)}>
      <h1 className="font-headline-lg text-3xl font-bold text-on-surface tracking-tight">Settings</h1>
      <p className="font-body-sm text-sm text-on-surface-variant">Configure your SmartScreen AI preferences and runtime environment.</p>
    </div>
  );
};