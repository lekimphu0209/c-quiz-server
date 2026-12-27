import { useEffect, useRef, useState } from 'react';
import { clsx } from 'clsx';
import { Timer } from 'lucide-react';

// Countdown timer — mm:ss, amber ≤ 5min, red pulse ≤ 60s.
export default function Countdown({ seconds, onTimeUp, className }) {
  const [remain, setRemain] = useState(seconds);
  const onTimeUpRef = useRef(onTimeUp);
  onTimeUpRef.current = onTimeUp;

  useEffect(() => {
    setRemain(seconds);
  }, [seconds]);

  useEffect(() => {
    if (remain <= 0) return;
    const t = setInterval(() => setRemain((r) => Math.max(0, r - 1)), 1000);
    return () => clearInterval(t);
  }, [remain > 0]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (remain === 0) onTimeUpRef.current?.();
  }, [remain]);

  const mm = String(Math.floor(remain / 60)).padStart(2, '0');
  const ss = String(remain % 60).padStart(2, '0');
  const danger = remain <= 60;
  const warn = remain <= 300 && !danger;

  return (
    <div
      className={clsx(
        'inline-flex items-center gap-2 px-4 py-2 rounded-xl font-mono text-lg font-extrabold tabular-nums border',
        danger
          ? 'bg-rose-50 text-rose-600 border-rose-300 dark:bg-rose-950 dark:text-rose-300 dark:border-rose-800 animate-pulse-soft'
          : warn
            ? 'bg-amber-50 text-amber-600 border-amber-300 dark:bg-amber-950 dark:text-amber-300 dark:border-amber-800'
            : 'bg-brand-50 text-brand-700 border-brand-200 dark:bg-brand-950 dark:text-brand-300 dark:border-brand-800',
        className
      )}
    >
      <Timer size={18} />
      {mm}:{ss}
    </div>
  );
}
