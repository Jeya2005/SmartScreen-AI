import { clsx } from 'clsx';

export interface ChipProps {
  children: React.ReactNode;
  variant?: 'default' | 'primary' | 'secondary' | 'tertiary' | 'error' | 'success';
  size?: 'sm' | 'md';
  className?: string;
  onClick?: () => void;
  onRemove?: () => void;
  removable?: boolean;
  icon?: React.ReactNode;
}

export const Chip = ({
  children,
  variant = 'default',
  size = 'md',
  className,
  onClick,
  onRemove,
  removable = false,
  icon,
}: ChipProps) => {
  const variantStyles = {
    default: 'bg-surface-container-high text-on-surface-variant border border-outline-variant/40',
    primary: 'chip-primary',
    secondary: 'chip-secondary',
    tertiary: 'chip-tertiary',
    error: 'chip-error',
    success: 'bg-green-500/15 text-green-400 border-green-500/35',
  };

  const sizeStyles = {
    sm: 'px-2 py-0.5 text-[10px]',
    md: 'px-2.5 py-0.5 text-[11px]',
  };

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    onClick?.();
  };

  const handleRemove = (e: React.MouseEvent) => {
    e.stopPropagation();
    onRemove?.();
  };

  return (
    <span
      className={clsx(
        'chip inline-flex items-center gap-1.5 font-label-sm rounded-full border',
        variantStyles[variant],
        sizeStyles[size],
        onClick && 'cursor-pointer hover:opacity-80',
        className
      )}
      onClick={handleClick}
    >
      {icon && <span className="flex-shrink-0">{icon}</span>}
      <span>{children}</span>
      {removable && (
        <button
          type="button"
          onClick={handleRemove}
          className="ml-1 p-0.5 rounded-full hover:bg-white/10 transition-colors flex items-center justify-center"
          aria-label="Remove"
        >
          <span className="material-symbols-outlined text-[16px]">close</span>
        </button>
      )}
    </span>
  );
};