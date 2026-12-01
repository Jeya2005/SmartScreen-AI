import { SettingsHeader } from './SettingsHeader';
import { RuntimeStatusCard } from './RuntimeStatusCard';
import { AppearanceCard } from './AppearanceCard';
import { ModelSettingsCard } from './ModelSettingsCard';
import { ProcessingSettingsCard } from './ProcessingSettingsCard';
import { AboutCard } from './AboutCard';
import { DataPrivacyCard } from './DataPrivacyCard';

export const SettingsPage = () => {
  return (
    <div className="flex-1 overflow-hidden">
      <main className="flex-1 overflow-y-auto bg-background p-4 md:p-8">
        <div className="max-w-[1440px] mx-auto flex flex-col gap-6">
          {/* Page Header */}
          <SettingsHeader />

          {/* Runtime Status - Full Width */}
          <RuntimeStatusCard />

          {/* Settings Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <AppearanceCard />
            <ModelSettingsCard />
            <ProcessingSettingsCard />
            <AboutCard />
            <DataPrivacyCard />
          </div>
        </div>
      </main>
    </div>
  );
};