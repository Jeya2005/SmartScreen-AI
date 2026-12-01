/**
 * Utility functions for formatting values in the SmartScreen AI frontend.
 */

/**
 * Format file size in human-readable format.
 * @param bytes - File size in bytes
 * @returns Formatted string (e.g., "800 B", "24.0 KB", "1.0 MB")
 */
export function formatFileSize(bytes: number | undefined | null): string {
  if (bytes === undefined || bytes === null || isNaN(bytes) || bytes < 0) {
    return '0 B';
  }

  if (bytes === 0) return '0 B';

  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let size = bytes;
  let unitIndex = 0;

  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex++;
  }

  return `${size.toFixed(unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
}

/**
 * Format processing time in human-readable format.
 * @param ms - Time in milliseconds
 * @returns Formatted string (e.g., "105 ms", "1.5 sec", "1 min 45 sec")
 */
export function formatProcessingTime(ms: number | undefined | null): string {
  if (ms === undefined || ms === null || isNaN(ms) || ms < 0) {
    return 'N/A';
  }

  if (ms < 1000) {
    return `${Math.round(ms)} ms`;
  }

  const seconds = ms / 1000;

  if (seconds < 60) {
    return `${seconds.toFixed(1)} sec`;
  }

  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = Math.round(seconds % 60);

  if (minutes < 60) {
    return remainingSeconds > 0 ? `${minutes} min ${remainingSeconds} sec` : `${minutes} min`;
  }

  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;

  if (hours < 24) {
    return remainingMinutes > 0 ? `${hours} hr ${remainingMinutes} min` : `${hours} hr`;
  }

  const days = Math.floor(hours / 24);
  const remainingHours = hours % 24;
  return remainingHours > 0 ? `${days} day${days !== 1 ? 's' : ''} ${remainingHours} hr` : `${days} day${days !== 1 ? 's' : ''}`;
}