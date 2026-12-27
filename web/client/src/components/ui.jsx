import { clsx } from 'clsx';
import { useEffect } from 'react';
import { X, Loader2 } from 'lucide-react';

// ---------- Button ----------
const btnVariants = {
  primary: 'bg-brand-600 text-white hover:bg-brand-500 active:bg-brand-700 shadow-sm',
  secondary: 'bg-white text-slate-700 border border-slate-300 hover:bg-slate-50 dark:bg-slate-800 dark:text-slate-200 dark:border-slate-600 dark:hover:bg-slate-700',
  danger: 'bg-rose-600 text-white hover:bg-rose-500 active:bg-rose-700 shadow-sm',
  success: 'bg-emerald-600 text-white hover:bg-emerald-500 active:bg-emerald-700 shadow-sm',
  ghost: 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800',
  outline: 'border border-brand-600 text-brand-600 hover:bg-brand-50 dark:hover:bg-brand-950',
};

export function Button({ variant = 'primary', size = 'md', loading, className, children, disabled, ...props }) {
  const sizes = {
    sm: 'px-3 h-9 text-xs rounded-lg',
    md: 'px-4 h-11 text-sm rounded-xl',
    lg: 'px-6 h-12 text-[15px] rounded-xl',
  };
  return (
    <button
      className={clsx(
        'inline-flex items-center justify-center gap-2 font-semibold transition-all duration-150 select-none',
        'focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-50 dark:focus-visible:ring-offset-slate-950',
        'disabled:opacity-50 disabled:pointer-events-none active:scale-[0.98]',
        btnVariants[variant],
        sizes[size],
        className
      )}
      disabled={disabled || loading}
      {...props}
    >
      {loading && <Loader2 size={16} className="animate-spin" />}
      {children}
    </button>
  );
}

// ---------- Card ----------
export function Card({ className, children, ...props }) {
  return (
    <div
      className={clsx(
        'bg-white/90 dark:bg-slate-900/90 backdrop-blur-sm border border-slate-200/80 dark:border-slate-800 rounded-3xl shadow-card',
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

// ---------- Input ----------
const wellBase =
  'w-full h-11 px-4 text-[14px] rounded-xl border border-slate-200 dark:border-slate-700/80 ' +
  'bg-slate-50/80 dark:bg-slate-800/60 text-slate-900 dark:text-slate-100 ' +
  'placeholder:text-slate-400 dark:placeholder:text-slate-500 ' +
  'focus:outline-none focus:ring-2 focus:ring-brand-500/60 focus:border-brand-500 ' +
  'transition-shadow';

export function Input({ className, ...props }) {
  return <input className={clsx(wellBase, className)} {...props} />;
}

export function Textarea({ className, ...props }) {
  return (
    <textarea
      className={clsx(
        wellBase,
        'h-auto min-h-[88px] py-2.5 resize-y',
        className
      )}
      {...props}
    />
  );
}

export function Select({ className, children, ...props }) {
  return (
    <select className={clsx(wellBase, 'appearance-none pr-9 bg-no-repeat', className)}
      style={{
        backgroundImage:
          "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%236b7280' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E\")",
        backgroundPosition: 'right 0.75rem center',
      }}
      {...props}
    >
      {children}
    </select>
  );
}

export function Field({ label, hint, error, children }) {
  return (
    <label className="block">
      {label && <span className="block text-[13px] font-semibold text-slate-700 dark:text-slate-300 mb-1.5">{label}</span>}
      {children}
      {hint && !error && <span className="block text-xs text-slate-500 mt-1.5">{hint}</span>}
      {error && <span className="block text-xs text-rose-600 dark:text-rose-400 mt-1.5 font-medium">{error}</span>}
    </label>
  );
}

// ---------- Badge ----------
const badgeTones = {
  green: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800',
  amber: 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300 border-amber-200 dark:border-amber-800',
  slate: 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300 border-slate-200 dark:border-slate-700',
  brand: 'bg-brand-100 text-brand-700 dark:bg-brand-950 dark:text-brand-300 border-brand-200 dark:border-brand-800',
  rose: 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300 border-rose-200 dark:border-rose-800',
  sky: 'bg-sky-100 text-sky-700 dark:bg-sky-950 dark:text-sky-300 border-sky-200 dark:border-sky-800',
};

export function Badge({ tone = 'slate', dot, className, children, ...props }) {
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1.5 px-2.5 py-0.5 text-xs font-bold rounded-full border',
        badgeTones[tone],
        className
      )}
      {...props}
    >
      {dot && <span className={clsx('w-1.5 h-1.5 rounded-full', dot)} />}
      {children}
    </span>
  );
}

export function StatusBadge({ status }) {
  const map = {
    WAITING: { tone: 'green', label: 'Chờ bắt đầu', dot: 'bg-emerald-500' },
    RUNNING: { tone: 'amber', label: 'Đang thi', dot: 'bg-amber-500 animate-pulse-soft' },
    FINISHED: { tone: 'slate', label: 'Đã kết thúc', dot: 'bg-slate-400' },
  };
  const s = map[status] || map.WAITING;
  return <Badge tone={s.tone} dot={s.dot}>{s.label}</Badge>;
}

// ---------- Modal ----------
export function Modal({ open, onClose, title, children, footer, wide }) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e) => e.key === 'Escape' && onClose?.();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-slate-950/50 backdrop-blur-sm animate-[fade-in_0.15s_ease-out]" onClick={onClose} />
      <div
        className={clsx(
          'relative w-full bg-white dark:bg-slate-900 rounded-2xl shadow-2xl border border-slate-200 dark:border-slate-700',
          'animate-[fade-in_0.18s_ease-out] max-h-[90vh] flex flex-col',
          wide ? 'max-w-3xl' : 'max-w-lg'
        )}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 dark:border-slate-700">
          <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">{title}</h3>
          <button onClick={onClose} className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800">
            <X size={18} />
          </button>
        </div>
        <div className="px-6 py-5 overflow-y-auto">{children}</div>
        {footer && <div className="px-6 py-4 border-t border-slate-200 dark:border-slate-700 flex justify-end gap-3">{footer}</div>}
      </div>
    </div>
  );
}

// ---------- Misc ----------
export function Spinner({ className }) {
  return <Loader2 size={20} className={clsx('animate-spin text-brand-500', className)} />;
}

export function EmptyState({ icon, title, desc, action }) {
  return (
    <div className="flex flex-col items-center justify-center py-14 text-center">
      {icon && <div className="mb-3 text-slate-300 dark:text-slate-600">{icon}</div>}
      <p className="font-bold text-slate-700 dark:text-slate-200">{title}</p>
      {desc && <p className="text-sm text-slate-500 mt-1 max-w-sm">{desc}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 dark:text-slate-50 tracking-tight">{title}</h1>
        {subtitle && <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  );
}
