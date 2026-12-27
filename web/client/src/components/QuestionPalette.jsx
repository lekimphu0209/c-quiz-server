import { clsx } from 'clsx';
import { Flag } from 'lucide-react';

// Question palette — grid of question buttons.
// states: answered (green), current (indigo ring), flagged (amber corner), default (slate)
export default function QuestionPalette({ count, current, answers, flags = [], onSelect }) {
  const cols = count <= 10 ? 5 : count <= 20 ? 5 : 6;
  return (
    <div
      className="grid gap-2"
      style={{ gridTemplateColumns: `repeat(${cols}, minmax(0,1fr))` }}
    >
      {Array.from({ length: count }, (_, i) => {
        const idx = i + 1;
        const answered = answers?.[idx] !== undefined && answers[idx] !== -1;
        const isCurrent = idx === current;
        const flagged = flags?.includes(idx);
        return (
          <button
            key={idx}
            onClick={() => onSelect(idx)}
            className={clsx(
              'relative aspect-square rounded-lg text-sm font-bold transition-all duration-150',
              'focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500',
              answered
                ? 'bg-emerald-500 text-white hover:bg-emerald-400'
                : 'bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:border-brand-400',
              isCurrent && 'ring-2 ring-brand-500 ring-offset-2 dark:ring-offset-slate-900 scale-105 z-10',
              flagged && !answered && 'border-amber-400 dark:border-amber-600'
            )}
            title={`Câu ${idx}${answered ? ' (đã trả lời)' : ''}${flagged ? ' (đánh dấu)' : ''}`}
          >
            {idx}
            {flagged && (
              <Flag size={10} className="absolute top-0.5 right-0.5 text-amber-500 fill-amber-400" />
            )}
          </button>
        );
      })}
    </div>
  );
}
