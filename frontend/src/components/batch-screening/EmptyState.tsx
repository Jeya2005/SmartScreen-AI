import { clsx } from 'clsx';

interface EmptyStateProps {
  className?: string;
}

export const EmptyState = ({ className }: EmptyStateProps) => {
  return (
    <div className={clsx('flex flex-col items-center justify-center h-full p-8 text-center', className)}>
      <div className="w-16 h-16 rounded-full bg-surface-container-high border border-outline-variant/40 flex items-center justify-center text-on-surface-variant mb-4">
        <span className="material-symbols-outlined text-[32px]">layers</span>
      </div>
      <h3 className="font-headline-sm text-on-surface mb-2">No Results Yet</h3>
      <p className="font-body-md text-on-surface-variant max-w-xs">
        Configure your batch screening parameters and click "Screen All Candidates" to see results here.
      </p>
    </div>
  );
};