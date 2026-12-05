// Léptető gombok (az elejére / vissza / előre / a végére) és a billentyűparancsok.
import { useEffect } from 'react';

export type Step = 'start' | 'prev' | 'next' | 'end';

/** Új állás az aktuális lépésszámból és a kért lépésből (0 … total). */
export const stepTo = (ply: number, total: number, step: Step): number =>
  step === 'start' ? 0 : step === 'end' ? total : step === 'prev' ? Math.max(0, ply - 1) : Math.min(total, ply + 1);

/** ← → Home End billentyűk; beviteli mezőben és módosító billentyűkkel nem aktív. */
export function useStepKeys(onStep: (s: Step) => void, enabled = true) {
  useEffect(() => {
    if (!enabled) return;
    const on = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      const t = e.target as HTMLElement | null;
      if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return;
      const map: Record<string, Step> = { ArrowLeft: 'prev', ArrowRight: 'next', Home: 'start', End: 'end' };
      const step = map[e.key];
      if (!step) return;
      e.preventDefault();
      onStep(step);
    };
    window.addEventListener('keydown', on);
    return () => window.removeEventListener('keydown', on);
  }, [onStep, enabled]);
}

const Icon = ({ d }: { d: string }) => (
  <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false"><path d={d} fill="currentColor" /></svg>
);
// Tömör, egyszerű nyílikonok (a lichess-féle léptető sor mintájára).
const ICONS = {
  start: 'M6 6h2.5v12H6zM20 6.8v10.4L10.5 12z',
  prev: 'M15.5 5.5 8 12l7.5 6.5-1.8 1.7L4.5 12l9.2-9.2z',
  next: 'M8.5 5.5 16 12l-7.5 6.5 1.8 1.7L19.5 12 10.3 2.8z',
  end: 'M15.5 6H18v12h-2.5zM4 6.8v10.4L13.5 12z',
};

export function StepNav({ ply, total, onStep }: { ply: number; total: number; onStep: (s: Step) => void }) {
  const btn = (step: Step, label: string, disabled: boolean) => (
    <button type="button" className="ghost stepbtn" aria-label={label} title={label} disabled={disabled} onClick={() => onStep(step)}>
      <Icon d={ICONS[step]} />
    </button>
  );
  return (
    <div className="stepnav" role="group" aria-label="Lépések közötti navigáció">
      {btn('start', 'Az elejére (Home)', ply <= 0)}
      {btn('prev', 'Egy lépés vissza (←)', ply <= 0)}
      {btn('next', 'Egy lépés előre (→)', ply >= total)}
      {btn('end', 'A végére (End)', ply >= total)}
    </div>
  );
}
