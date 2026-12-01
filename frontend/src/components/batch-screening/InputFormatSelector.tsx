import { clsx } from 'clsx';

interface InputFormatSelectorProps {
  value: 'multi-file' | 'zip';
  onChange: (value: 'multi-file' | 'zip') => void;
  className?: string;
}

export const InputFormatSelector = ({ value, onChange, className }: InputFormatSelectorProps) => {
  return (
    <div className={clsx('flex flex-col gap-2', className)}>
      <label className="section-label">Input Format</label>
      <div className="toggle-group">
        <button
          type="button"
          onClick={() => onChange('multi-file')}
          className={clsx(
            'toggle-btn-active',
            value === 'multi-file' && 'bg-surface-container-high text-primary shadow border border-outline-variant/40'
          )}
          aria-pressed={value === 'multi-file'}
        >
          Multi-file
        </button>
        <button
          type="button"
          onClick={() => onChange('zip')}
          className={clsx(
            'toggle-btn-inactive',
            value === 'zip' && 'bg-surface-container-high text-primary shadow border border-outline-variant/40'
          )}
          aria-pressed={value === 'zip'}
        >
          ZIP Archive
        </button>
      </div>
    </div>
  );
};