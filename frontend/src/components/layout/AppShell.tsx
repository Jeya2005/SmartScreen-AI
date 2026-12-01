import { useLocation, useNavigate } from 'react-router-dom';
import { NavigationRail } from './NavigationRail';
import { TopHeader } from './TopHeader';
import { MobileBottomNav } from './MobileBottomNav';
import { clsx } from 'clsx';

export interface AppShellProps {
  children: React.ReactNode;
  className?: string;
}

const navItems = [
  { id: 'dashboard', label: 'Dashboard', icon: 'dashboard' },
  { id: 'single-screen', label: 'Single Screen', icon: 'description' },
  { id: 'batch-screen', label: 'Batch Screen', icon: 'layers', activeIcon: 'layers' },
  { id: 'settings', label: 'Settings', icon: 'settings' },
];

export const AppShell = ({ children, className }: AppShellProps) => {
  const location = useLocation();
  const navigate = useNavigate();

  // Extract the current route from the location pathname
  const getActiveNav = () => {
    const path = location.pathname;
    if (path.startsWith('/single-screen')) return 'single-screen';
    if (path.startsWith('/batch-screen')) return 'batch-screen';
    if (path.startsWith('/settings')) return 'settings';
    if (path.startsWith('/dashboard')) return 'dashboard';
    return 'batch-screen'; // default
  };

  const activeNav = getActiveNav();

  const handleItemClick = (id: string) => {
    switch (id) {
      case 'single-screen':
        navigate('/single-screen');
        break;
      case 'batch-screen':
        navigate('/batch-screen');
        break;
      case 'settings':
        navigate('/settings');
        break;
      case 'dashboard':
        navigate('/dashboard');
        break;
      default:
        navigate('/batch-screen');
    }
  };

return (
    <div className={clsx('bg-background min-h-screen w-full flex flex-col md:flex-row', className)}>
      <NavigationRail items={navItems} activeItem={activeNav} onItemClick={handleItemClick} />
      <div className="flex flex-col flex-1 h-screen relative bg-background md:w-[calc(100vw-72px)]">
        <TopHeader />
        <main className="flex-1 overflow-y-auto bg-background">
          {children}
        </main>
      </div>
      <MobileBottomNav items={navItems} activeItem={activeNav} onItemClick={handleItemClick} />
    </div>
  );
};