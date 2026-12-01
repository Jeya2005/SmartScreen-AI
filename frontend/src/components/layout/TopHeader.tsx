import { clsx } from 'clsx';
import { useEffect, useState } from 'react';
import { useAuth } from '../../auth/AuthContext';

interface TopHeaderProps {
  className?: string;
}

export const TopHeader = ({ className }: TopHeaderProps) => {
  const [isDarkMode, setIsDarkMode] = useState(true);
  const { username, logout } = useAuth();

  useEffect(() => {
    const checkDarkMode = () => {
      if (typeof window !== 'undefined') {
        const dark = document.documentElement.classList.contains('dark');
        setIsDarkMode(dark);
      }
    };
    checkDarkMode();
    const observer = new MutationObserver(checkDarkMode);
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
    return () => observer.disconnect();
  }, []);

  return (
    <header className={clsx('top-header', className)} role="banner">
      <div className="flex items-center gap-4">
        <div className="md:hidden flex items-center">
          <button className="text-on-surface-variant hover:text-on-surface p-1" aria-label="Menu">
            <span className="material-symbols-outlined">menu</span>
          </button>
        </div>
        <h1 className="font-headline-sm md:font-headline-md font-bold text-primary tracking-tight">
          SmartScreen AI
        </h1>
      </div>
      <div className="flex items-center gap-2 md:gap-4">
        <button
          aria-label="Toggle Dark Mode"
          aria-pressed={isDarkMode}
          className="w-9 h-9 flex items-center justify-center rounded-lg text-on-surface-variant hover:text-primary hover:bg-surface-container transition-colors"
        >
          <span className="material-symbols-outlined text-[20px]">{isDarkMode ? 'light_mode' : 'dark_mode'}</span>
        </button>
        <button
          aria-label="Notifications"
          className="w-9 h-9 flex items-center justify-center rounded-lg text-on-surface-variant hover:text-primary hover:bg-surface-container transition-colors relative"
        >
          <span className="material-symbols-outlined text-[20px]">notifications</span>
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-primary rounded-full ring-2 ring-surface-container-lowest" />
        </button>
        <button className="hidden md:flex bg-primary hover:bg-primary-container text-on-primary font-body-sm font-semibold text-body-sm px-4 py-2 rounded-lg transition-all items-center gap-2 shadow-lg shadow-primary/20">
          <span className="material-symbols-outlined text-[18px]">person_add</span>
          Add Candidate
        </button>
        <span className="hidden sm:inline max-w-[140px] truncate text-xs text-on-surface-variant" title={username || ''}>{username}</span>
        <button
          type="button"
          onClick={() => { void logout().catch(() => window.alert('Sign out failed. Check the API connection and retry.')); }}
          className="rounded-lg border border-outline-variant px-3 py-2 text-xs font-semibold text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-colors"
          aria-label="Sign out"
        >
          Sign out
        </button>
      </div>
    </header>
  );
};