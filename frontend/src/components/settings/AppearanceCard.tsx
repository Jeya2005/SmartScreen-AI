import { useState, useEffect } from 'react';
import { Card, CardHeader, CardContent } from '../ui/Card';
import { Button } from '../ui/Button';

export const AppearanceCard = () => {
  const [darkMode, setDarkMode] = useState(() => {
    if (typeof window !== 'undefined') {
      return localStorage.getItem('darkMode') !== 'false';
    }
    return true;
  });
  const [compactMode, setCompactMode] = useState(() => {
    if (typeof window !== 'undefined') {
      return localStorage.getItem('compactMode') === 'true';
    }
    return false;
  });

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
    localStorage.setItem('darkMode', darkMode.toString());
  }, [darkMode]);

  useEffect(() => {
    if (compactMode) {
      document.documentElement.classList.add('compact');
    } else {
      document.documentElement.classList.remove('compact');
    }
    localStorage.setItem('compactMode', compactMode.toString());
  }, [compactMode]);

  return (
    <Card padding="lg">
      <CardHeader>
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-secondary/10 flex items-center justify-center">
            <span className="material-symbols-outlined text-secondary text-[18px]">palette</span>
          </div>
          <h2 className="font-headline-sm text-headline-sm text-on-surface font-semibold">Appearance</h2>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-6">
          <div>
            <div className="flex items-center justify-between mb-3">
              <div>
                <h3 className="font-label-md text-label-md text-on-surface font-medium">Theme</h3>
                <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">Choose your preferred color scheme</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant={darkMode ? 'primary' : 'secondary'}
                size="md"
                onClick={() => setDarkMode(true)}
                leftIcon={<span className="material-symbols-outlined text-[18px]">dark_mode</span>}
                className="flex-1"
              >
                Dark
              </Button>
              <Button
                variant={!darkMode ? 'primary' : 'secondary'}
                size="md"
                onClick={() => setDarkMode(false)}
                leftIcon={<span className="material-symbols-outlined text-[18px]">light_mode</span>}
                className="flex-1"
              >
                Light
              </Button>
            </div>
          </div>

          <div className="border-t border-outline-variant/50 pt-6">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h3 className="font-label-md text-label-md text-on-surface font-medium">Density</h3>
                <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">Adjust UI spacing and compactness</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant={compactMode ? 'primary' : 'secondary'}
                size="md"
                onClick={() => setCompactMode(true)}
                leftIcon={<span className="material-symbols-outlined text-[18px]">view_comfy</span>}
                className="flex-1"
              >
                Compact
              </Button>
              <Button
                variant={!compactMode ? 'primary' : 'secondary'}
                size="md"
                onClick={() => setCompactMode(false)}
                leftIcon={<span className="material-symbols-outlined text-[18px]">view_cozy</span>}
                className="flex-1"
              >
                Comfortable
              </Button>
            </div>
          </div>

          <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
            <div className="flex items-center gap-3">
              <span className="material-symbols-outlined text-tertiary text-[20px]">info</span>
              <div>
                <p className="font-label-sm text-label-sm text-on-surface font-medium">Note</p>
                <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                  Theme and density preferences are stored locally in your browser.
                  The application uses the Obsidian Precision dark theme by default.
                </p>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};