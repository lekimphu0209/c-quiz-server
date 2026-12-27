import { useEffect } from 'react';
import { AlertTriangle, X } from 'lucide-react';
import useAppStore from '../store';

// Global dismissible banner driven by store.banner (e.g. mất kết nối).
export default function GlobalBanner() {
  const banner = useAppStore((s) => s.banner);
  const setBanner = useAppStore((s) => s.setBanner);

  useEffect(() => {
    if (!banner) return;
    const t = setTimeout(() => setBanner(null), 8000);
    return () => clearTimeout(t);
  }, [banner, setBanner]);

  if (!banner) return null;
  const tones = {
    error: 'bg-rose-600 text-white',
    warn: 'bg-amber-500 text-white',
    info: 'bg-brand-600 text-white',
  };
  return (
    <div className={`fixed top-3 left-1/2 -translate-x-1/2 z-[60] flex items-center gap-3 px-4 py-2.5 rounded-xl shadow-lg text-sm font-semibold animate-[fade-in_0.2s_ease-out] ${tones[banner.kind] || tones.info}`}>
      <AlertTriangle size={16} />
      <span>{banner.text}</span>
      <button onClick={() => setBanner(null)} className="p-0.5 rounded hover:bg-white/20"><X size={15} /></button>
    </div>
  );
}
