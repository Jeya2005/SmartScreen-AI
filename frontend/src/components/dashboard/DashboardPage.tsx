import { useEffect, useState, useMemo } from 'react';
import { DashboardHeader } from './DashboardHeader';
import { MetricsGrid } from './MetricsGrid';
import { CategoryDistributionCard } from './CategoryDistributionCard';
import { TopDetectedSkillsCard } from './TopDetectedSkillsCard';
import { RecentScreeningsCard } from './RecentScreeningsCard';
import { apiClient } from '../../api/client';
import type { DashboardStats, HistoryItem } from '../../types';

export const DashboardPage = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentScreenings, setRecentScreenings] = useState<HistoryItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboardData = async () => {
    try {
      setError(null);

      const [statsData, historyData] = await Promise.all([
        apiClient.getDashboardStats(),
        apiClient.getHistory(1, 10),
      ]);

      setStats(statsData);
      setRecentScreenings(historyData.items);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load dashboard data';
      setError(message);
      console.error('Dashboard error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const formatTimeAgo = (timestamp: string): string => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins} min${diffMins !== 1 ? 's' : ''} ago`;
    if (diffHours < 24) return `${diffHours} hr${diffHours !== 1 ? 's' : ''} ago`;
    return `${diffDays} day${diffDays !== 1 ? 's' : ''} ago`;
  };

  const mappedScreenings = useMemo(() => {
    return recentScreenings.map((item) => ({
      name: item.name || 'Unknown Candidate',
      role: item.category,
      jdSemanticSimilarity: item.jd_semantic_similarity ?? null,
      timeAgo: formatTimeAgo(item.ts),
    }));
  }, [recentScreenings]);

  return (
    <div className="flex-1 overflow-hidden">
      <main className="flex-1 bg-background p-4 md:p-8">
        <div className="max-w-[1440px] mx-auto flex flex-col gap-6">
          {/* Page Header */}
          <DashboardHeader />

          {isLoading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="bg-surface-container-low border border-outline-variant/70 rounded-xl p-5 animate-pulse">
                  <div className="h-4 bg-surface-container-high rounded w-3/4 mb-2" />
                  <div className="h-8 bg-surface-container-high rounded w-1/2" />
                </div>
              ))}
            </div>
          ) : error ? (
            <div className="bg-error/10 border border-error/30 rounded-xl p-6 text-center">
              <span className="material-symbols-outlined text-error text-4xl mb-2 block">error</span>
              <p className="text-error font-medium">Failed to load dashboard</p>
              <p className="text-on-surface-variant text-sm mt-1">{error}</p>
              <button
                onClick={fetchDashboardData}
                className="mt-4 px-4 py-2 bg-primary text-on-primary rounded-lg hover:bg-primary-container transition-colors"
              >
                Retry
              </button>
            </div>
          ) : (
            <>
              {/* Top Row: Hero Metric Cards */}
              <MetricsGrid
                totalScreened={stats?.total_screened}
                avgConfidence={stats?.avg_confidence}
                topCategory={stats?.top_category}
                successfulMatches={stats?.successful_matches}
              />

              {/* Middle Grid: Analytics */}
              <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <CategoryDistributionCard
                  items={stats?.category_distribution
                    ? (() => {
                        const total = Object.values(stats.category_distribution).reduce((a, b) => a + b, 0);
                        return Object.entries(stats.category_distribution).map(([name, count], index) => ({
                          name,
                          percentage: total > 0 ? Math.round((count / total) * 100) : 0,
                          color: (['primary', 'secondary', 'tertiary', 'outline'][index] || 'primary') as 'primary' | 'secondary' | 'tertiary' | 'outline',
                        }));
                      })()
                    : undefined}
                />
                <TopDetectedSkillsCard
                  items={stats?.top_skills ? Object.entries(stats.top_skills).slice(0, 5).map(([name, count], index) => ({
                    name,
                    count,
                    highlighted: index < 2,
                  })) : undefined}
                />
              </section>

              {/* Bottom Section: Recent Screenings */}
              <RecentScreeningsCard
                items={mappedScreenings}
              />
            </>
          )}
        </div>
      </main>
    </div>
  );
};