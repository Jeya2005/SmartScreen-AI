import { clsx } from 'clsx';

export interface MobileBottomNavProps {
  items: Array<{ id: string; label: string; icon: string; activeIcon?: string }>;
  activeItem: string;
  onItemClick: (id: string) => void;
  className?: string;
}

export const MobileBottomNav = ({ items, activeItem, onItemClick, className }: MobileBottomNavProps) => {
  return (
    <nav className={clsx('mobile-bottom-nav', className)} role="navigation" aria-label="Mobile navigation">
      {items.map((item) => {
        const isActive = activeItem === item.id;
        return (
          <button
            key={item.id}
            onClick={() => onItemClick(item.id)}
            className={clsx(
              'flex flex-col items-center justify-center w-full h-full transition-colors',
              isActive ? 'text-primary border-t-2 border-primary mt-[-2px] bg-primary/10' : 'text-on-surface-variant hover:text-primary'
            )}
            aria-current={isActive ? 'page' : undefined}
            aria-label={item.label}
          >
            <span className={clsx('material-symbols-outlined', isActive && 'icon-fill')}>
              {isActive && item.activeIcon ? item.activeIcon : item.icon}
            </span>
          </button>
        );
      })}
    </nav>
  );
};