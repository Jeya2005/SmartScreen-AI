import { clsx } from 'clsx';
import { Chip } from '../ui/Chip';

export interface CandidateHeroProps {
  name: string;
  role: string;
  location?: string;
  email?: string;
  experience?: string;
  /** Experimental-model support warning; rendered as an amber warning chip when present. */
  experimentalFlag?: string;
  className?: string;
}

export const CandidateHero = ({
  name,
  role,
  location,
  email,
  experience,
  experimentalFlag,
  className,
}: CandidateHeroProps) => {
  return (
    <div className={clsx('flex items-start gap-4', className)}>
      <div className="w-20 h-20 rounded-2xl bg-surface-container-high flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-surface-variant text-[32px]">person</span>
      </div>
      <div className="flex flex-col min-w-0">
        <div className="flex flex-wrap items-center gap-2 mb-1">
          <h1 className="font-headline-lg text-headline-lg text-on-surface tracking-tight font-bold">{name}</h1>
          <Chip variant="primary" size="sm" className="font-semibold tracking-wide uppercase">
            {role}
          </Chip>
          {experimentalFlag && (
            <Chip
              variant="secondary"
              size="sm"
              className="font-semibold tracking-wide"
              icon={<span className="material-symbols-outlined text-[14px]">science</span>}
            >
              {experimentalFlag}
            </Chip>
          )}
        </div>

        {/* Metadata Pills */}
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1 text-on-surface-variant font-body-sm text-body-sm">
          {location && (
            <span className="flex items-center gap-1">
              <span className="material-symbols-outlined text-[16px] text-outline">location_on</span>
              {location}
            </span>
          )}
          {email && (
            <span className="flex items-center gap-1">
              <span className="material-symbols-outlined text-[16px] text-outline">mail</span>
              {email}
            </span>
          )}
          {experience && (
            <span className="flex items-center gap-1">
              <span className="material-symbols-outlined text-[16px] text-outline">work_history</span>
              {experience}
            </span>
          )}
        </div>
      </div>
    </div>
  );
};