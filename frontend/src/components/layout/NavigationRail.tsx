import { clsx } from 'clsx';

export interface NavItem {
  id: string;
  label: string;
  icon: string;
  activeIcon?: string;
  href?: string;
  onClick?: () => void;
}

interface NavigationRailProps {
  items: NavItem[];
  activeItem: string;
  onItemClick: (id: string) => void;
  className?: string;
}

export const NavigationRail = ({ items, activeItem, onItemClick, className }: NavigationRailProps) => {
  return (
    <nav className={clsx('nav-rail', className)} role="navigation" aria-label="Main navigation">
      <div className="mb-8 mt-2 w-10 h-10 rounded-xl bg-primary-container/20 border border-primary/40 flex items-center justify-center shadow-lg shadow-primary/10">
        <span className="font-headline-lg text-primary font-bold" style={{ fontSize: '20px' }}>
          S
        </span>
      </div>
      <div className="flex flex-col w-full gap-2 items-center flex-1">
        {items.map((item) => {
          const isActive = activeItem === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onItemClick(item.id)}
              className={clsx(
                isActive ? 'nav-item-active' : 'nav-item',
                'w-full py-3 flex justify-center items-center transition-all duration-200 ease-in-out group'
              )}
              title={item.label}
              aria-current={isActive ? 'page' : undefined}
              aria-label={item.label}
            >
              <span
                className={clsx(
                  'material-symbols-outlined group-hover:scale-110 transition-transform',
                  isActive && 'icon-fill text-primary'
                )}
              >
                {isActive && item.activeIcon ? item.activeIcon : item.icon}
              </span>
            </button>
          );
        })}
      </div>
      <div className="flex flex-col w-full gap-2 items-center mb-4">
        <button
          className="w-full py-3 flex justify-center items-center text-on-surface-variant hover:text-error hover:bg-surface-container/60 transition-all duration-200 ease-in-out group"
          title="Logout"
          aria-label="Logout"
        >
          <span className="material-symbols-outlined group-hover:scale-110 transition-transform">logout</span>
        </button>
      </div>
    </nav>
  );
};