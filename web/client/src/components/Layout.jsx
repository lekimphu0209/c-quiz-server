import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard, DoorOpen, History, ShieldCheck, LogOut,
  GraduationCap, Moon, Sun, Menu, X,
} from 'lucide-react';
import { clsx } from 'clsx';
import { useState } from 'react';
import useAppStore from '../store';
import { net } from '../net';
import { buildCmd } from '../proto';
import { Badge } from './ui';

const NAV = [
  { to: '/', label: 'Tổng quan', icon: LayoutDashboard, end: true },
  { to: '/rooms', label: 'Phòng thi', icon: DoorOpen },
  { to: '/history', label: 'Lịch sử', icon: History },
];

// admin quản lý + giám thị: tạo phòng cho thí sinh nhưng không tham gia thi/luyện tập
const ADMIN_NAV = [
  { to: '/', label: 'Tổng quan', icon: LayoutDashboard, end: true },
  { to: '/rooms', label: 'Phòng thi', icon: DoorOpen },
  { to: '/history', label: 'Kết quả thi', icon: History },
  { to: '/admin', label: 'Ngân hàng câu hỏi', icon: ShieldCheck },
];

function NavItems({ onNavigate }) {
  const { role } = useAppStore();
  const items = role === 'admin' ? ADMIN_NAV : NAV;
  return (
    <>
      {items.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onNavigate}
          className={({ isActive }) =>
            clsx(
              'flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-[14px] font-semibold transition-all duration-150',
              isActive
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-400 hover:bg-slate-200/60 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-slate-100'
            )
          }
        >
          <Icon size={18} strokeWidth={2.2} />
          {label}
        </NavLink>
      ))}
    </>
  );
}

export default function Layout({ children }) {
  const { username, role, connState, dark, toggleDark, clearAuth } = useAppStore();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const logout = () => {
    const token = useAppStore.getState().token;
    if (token) net.request(buildCmd('LOGOUT', token));
    clearAuth();
    navigate('/login');
  };

  const connBadge = {
    connected: <Badge tone="green" dot="bg-emerald-500">Trực tuyến</Badge>,
    connecting: <Badge tone="amber" dot="bg-amber-500 animate-pulse-soft">Đang kết nối…</Badge>,
    disconnected: <Badge tone="rose" dot="bg-rose-500">Mất kết nối</Badge>,
  }[connState] || null;

  const sidebarBody = (
    <div className="flex flex-col h-full">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 h-16 border-b border-slate-200/70 dark:border-slate-800">
        <div className="w-9 h-9 rounded-xl bg-brand-600 flex items-center justify-center text-white shadow-sm">
          <GraduationCap size={20} />
        </div>
        <div className="min-w-0">
          <p className="font-extrabold text-slate-900 dark:text-white leading-tight tracking-tight">C-Quiz</p>
          <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate">Thi trắc nghiệm trực tuyến</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        <NavItems onNavigate={() => setMobileOpen(false)} />
      </nav>

      {/* Footer: conn + user */}
      <div className="p-3 border-t border-slate-200/70 dark:border-slate-800 space-y-2.5">
        <div className="flex items-center justify-between px-1">
          {connBadge}
          <button
            onClick={toggleDark}
            className="p-2 rounded-lg text-slate-500 hover:bg-slate-200/60 dark:hover:bg-slate-800 transition-colors"
            title="Đổi giao diện sáng/tối"
          >
            {dark ? <Sun size={17} /> : <Moon size={17} />}
          </button>
        </div>
        <div className="flex items-center gap-2.5 px-2 py-1.5 rounded-xl bg-slate-100/80 dark:bg-slate-800/50">
          <div className="w-8 h-8 rounded-full bg-brand-600 text-white flex items-center justify-center text-xs font-bold shrink-0">
            {username?.[0]?.toUpperCase() || '?'}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-bold text-slate-800 dark:text-slate-100 truncate">{username}</p>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">{role === 'admin' ? 'Quản trị viên' : 'Thí sinh'}</p>
          </div>
          <button onClick={logout} className="p-2 rounded-lg text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/50 transition-colors" title="Đăng xuất">
            <LogOut size={17} />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex">
      {/* Desktop sidebar */}
      <aside className="w-64 shrink-0 hidden lg:flex flex-col bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border-r border-slate-200/70 dark:border-slate-800 sticky top-0 h-screen">
        {sidebarBody}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="lg:hidden fixed inset-0 z-50">
          <div className="absolute inset-0 bg-slate-950/50 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="absolute left-0 top-0 bottom-0 w-72 bg-white dark:bg-slate-900 shadow-2xl flex flex-col animate-[fade-in_0.2s_ease-out]">
            <button onClick={() => setMobileOpen(false)} className="absolute right-3 top-4 p-2 text-slate-400 hover:text-slate-600">
              <X size={20} />
            </button>
            {sidebarBody}
          </aside>
        </div>
      )}

      {/* Main */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Mobile top bar */}
        <div className="lg:hidden flex items-center justify-between px-4 h-14 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border-b border-slate-200/70 dark:border-slate-800 sticky top-0 z-30">
          <div className="flex items-center gap-2.5">
            <button onClick={() => setMobileOpen(true)} className="p-1.5 -ml-1 text-slate-600 dark:text-slate-300">
              <Menu size={22} />
            </button>
            <div className="w-7 h-7 rounded-lg bg-brand-600 flex items-center justify-center text-white">
              <GraduationCap size={16} />
            </div>
            <span className="font-extrabold text-slate-900 dark:text-white tracking-tight">C-Quiz</span>
          </div>
          <div className="flex items-center gap-2">
            {connState === 'connected' ? <span className="w-2 h-2 rounded-full bg-emerald-500" /> : <span className="w-2 h-2 rounded-full bg-rose-500" />}
            <button onClick={toggleDark} className="p-1.5 text-slate-500">{dark ? <Sun size={17} /> : <Moon size={17} />}</button>
          </div>
        </div>

        <main className="flex-1 w-full mx-auto px-4 sm:px-6 lg:px-10 py-6 lg:py-8 max-w-[1400px] animate-[fade-in_0.2s_ease-out]">
          {children}
        </main>
      </div>
    </div>
  );
}
