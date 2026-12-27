import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  GraduationCap, Eye, EyeOff, Wifi, WifiOff, FlaskConical, Loader2,
  Timer, Trophy, Users, ChevronDown, Settings2,
} from 'lucide-react';
import { clsx } from 'clsx';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, parseQrec, blankAnswers, checkUsername } from '../proto';
import { useNetHandlers } from '../hooks';
import { Button, Input, Field } from '../components/ui';
import { toast } from 'sonner';

export default function LoginPage() {
  const navigate = useNavigate();
  const { connHost, connPort, connState, setConn, setAuth, setExam } = useAppStore();

  const [host, setHost] = useState(connHost);
  const [port, setPort] = useState(connPort);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [mode, setMode] = useState('LOGIN');
  const [showAdv, setShowAdv] = useState(false);
  const [showPass, setShowPass] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const pingServer = () =>
    new Promise((resolve, reject) => {
      const timer = setTimeout(() => { off(); reject(new Error('Server không phản hồi (PING timeout)')); }, 6000);
      const off = net.on('response', (p) => {
        if (p === 'OK|PONG') { clearTimeout(timer); off(); resolve(); }
        else if (p.startsWith('ERR|')) { clearTimeout(timer); off(); reject(new Error(parseErr(p).message)); }
      });
      net.request('PING');
    });

  const ensureConnected = async () => {
    if (net.connected) return;
    const h = host.trim();
    const p = port.trim();
    setConn('connecting', h, p);
    await net.connect(h || undefined, p || undefined);
    await pingServer();
  };

  useNetHandlers({
    onResponse: (payload, cmd) => {
      setBusy(false);

      if (payload.startsWith('ERR|')) {
        setError(parseErr(payload).message);
        return;
      }
      const parts = payload.split('|');

      if (cmd === 'REGISTER') {
        if (parts[0] === 'OK') {
          toast.success('Đăng ký thành công! Hãy đăng nhập.');
          setError('');
          setConfirm('');
          setMode('LOGIN');
        }
      } else if (cmd === 'LOGIN') {
        if (parts[0] === 'OK' && parts.length >= 3) {
          const token = parts[1];
          const role = parts[2];
          setAuth({ token, username: username.trim(), role });
          net.enableReconnect();
          setConn('connected', host.trim(), port.trim());

          if (parts.length >= 5 && parts[3] === 'RESUME') {
            const rid = parseInt(parts[4], 10);
                        net.request('RESUME', buildCmd('RESUME', token, rid));
            setBusy(true);
            return;
          }
          navigate('/', { replace: true });
        }
      } else if (cmd === 'RESUME') {
        if (parts[0] === 'OK' && parts.length >= 6) {
          const rid = parseInt(parts[2], 10);
          const n = parseInt(parts[3], 10);
          const secLeft = parseInt(parts[4], 10);
          const mask = parts[5] || '';
          const questions = parts.slice(6).map(parseQrec).filter(Boolean);
          setExam({ rid, n, sec: secLeft, questions, answers: blankAnswers(n), mode: 'room', flags: [], mask, resumed: true });
          navigate('/exam', { replace: true });
        } else {
          navigate('/', { replace: true });
        }
      }
    },
    onEvent: () => {},
  });

  const submit = async (kind) => {
    setError('');
    const u = username.trim();
    const p = password;
    if (!u || !p) { setError('Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.'); return; }
    if (kind === 'REGISTER') {
      const uErr = checkUsername(u);
      if (uErr) { setError(uErr); return; }
      if (p.length < 6 || p.length > 64) { setError('Mật khẩu phải từ 6 đến 64 ký tự.'); return; }
      if (p !== confirm) { setError('Mật khẩu nhập lại chưa khớp.'); return; }
    } else if (u.includes('@')) {
      setError('Tên đăng nhập không phải email (3-20 ký tự: chữ, số, _).');
      return;
    }
    setBusy(true);
    try {
      await ensureConnected();
            net.request(kind, buildCmd(kind, u, p));
    } catch (e) {
      setBusy(false);
      setError(e.message || 'Không thể kết nối tới server.');
    }
  };

  const connIcon = connState === 'connected'
    ? <Wifi size={14} className="text-emerald-500" />
    : connState === 'connecting'
      ? <Loader2 size={14} className="text-amber-500 animate-spin" />
      : <WifiOff size={14} className="text-slate-400" />;

  const isRegister = mode === 'REGISTER';
  const usernameHint = isRegister && username.trim() ? checkUsername(username.trim()) : '';

  const FEATURES = [
    { icon: Users, title: 'Thi phòng thời gian thực', desc: 'Cả phòng nhận cùng một đề, cùng lúc.' },
    { icon: Timer, title: 'Luyện tập theo chủ đề', desc: 'Chọn độ khó, chủ đề, chấm điểm ngay.' },
    { icon: Trophy, title: 'Xếp hạng và thống kê', desc: 'Theo dõi tiến bộ qua từng bài làm.' },
  ];

  return (
    <div className="min-h-screen grid lg:grid-cols-[1.05fr_1fr]">
      {/* Brand panel */}
      <aside className="hidden lg:flex flex-col justify-between bg-brand-800 text-white p-12 xl:p-16 relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-brand-600/40 blur-3xl" />
        <div className="absolute -left-16 bottom-0 w-80 h-80 rounded-full bg-amber-500/10 blur-3xl" />
        <div className="relative flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-white/15 flex items-center justify-center">
            <GraduationCap size={24} />
          </div>
          <span className="text-xl font-extrabold tracking-tight">C-Quiz</span>
        </div>

        <div className="relative max-w-md">
          <h1 className="text-4xl xl:text-5xl font-extrabold leading-tight tracking-tight">
            Thi trắc nghiệm trực tuyến, công bằng và tức thì.
          </h1>
          <p className="mt-4 text-brand-100 text-lg leading-relaxed">
            Tạo phòng thi, làm bài và nhận kết quả ngay khi hết giờ.
          </p>
          <ul className="mt-10 space-y-5">
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <li key={title} className="flex items-start gap-4">
                <span className="w-10 h-10 shrink-0 rounded-xl bg-white/10 flex items-center justify-center">
                  <Icon size={19} />
                </span>
                <span>
                  <span className="block font-bold">{title}</span>
                  <span className="block text-sm text-brand-200">{desc}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
<div />
      </aside>

      {/* Form panel */}
      <main className="flex items-center justify-center p-5 sm:p-10">
        <div className="w-full max-w-[400px] animate-[fade-in_0.3s_ease-out]">
          <div className="lg:hidden flex items-center gap-2.5 mb-8">
            <div className="w-10 h-10 rounded-xl bg-brand-600 text-white flex items-center justify-center">
              <GraduationCap size={22} />
            </div>
            <span className="text-xl font-extrabold text-slate-900 dark:text-white tracking-tight">C-Quiz</span>
          </div>

          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            {isRegister ? 'Tạo tài khoản' : 'Chào mừng trở lại'}
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {isRegister ? 'Đăng ký để tham gia thi và lưu lịch sử làm bài.' : 'Đăng nhập để vào phòng thi hoặc luyện tập.'}
          </p>

          <div role="tablist" className="mt-6 grid grid-cols-2 p-1 rounded-xl bg-slate-200/70 dark:bg-slate-800">
            {[['LOGIN', 'Đăng nhập'], ['REGISTER', 'Đăng ký']].map(([key, label]) => (
              <button
                key={key}
                role="tab"
                aria-selected={mode === key}
                onClick={() => { setMode(key); setError(''); }}
                className={clsx(
                  'h-9 rounded-lg text-sm font-semibold transition-all',
                  mode === key
                    ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm'
                    : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
                )}
              >
                {label}
              </button>
            ))}
          </div>

          <form
            className="mt-6 space-y-4"
            onSubmit={(e) => { e.preventDefault(); submit(mode); }}
            noValidate
          >
            <Field
              label="Tên đăng nhập"
              hint={isRegister ? '3-20 ký tự: chữ không dấu, số, dấu gạch dưới (không dùng email).' : undefined}
              error={usernameHint}
            >
              <Input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="vd: sinhvien01"
                autoComplete="username"
                autoFocus
              />
            </Field>

            <Field label="Mật khẩu" hint={isRegister ? '6-64 ký tự.' : undefined}>
              <div className="relative">
                <Input
                  type={showPass ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Nhập mật khẩu"
                  autoComplete={isRegister ? 'new-password' : 'current-password'}
                  className="pr-11"
                />
                <button
                  type="button"
                  onClick={() => setShowPass((s) => !s)}
                  aria-label={showPass ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}
                  className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                >
                  {showPass ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </Field>

            {isRegister && (
              <Field label="Nhập lại mật khẩu">
                <Input
                  type={showPass ? 'text' : 'password'}
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                  placeholder="Nhập lại mật khẩu"
                  autoComplete="new-password"
                />
              </Field>
            )}

            {error && (
              <div role="alert" className="px-3.5 py-2.5 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm font-medium animate-[fade-in_0.15s_ease-out]">
                {error}
              </div>
            )}

            <Button type="submit" loading={busy} size="lg" className="w-full">
              {isRegister ? 'Tạo tài khoản' : 'Đăng nhập'}
            </Button>
          </form>

          <div className="mt-6 pt-5 border-t border-slate-200 dark:border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
                {connIcon}
                {connState === 'connected' ? 'Đã kết nối máy chủ' : connState === 'connecting' ? 'Đang kết nối…' : 'Chưa kết nối'}
              </span>
              <button
                type="button"
                onClick={() => setShowAdv((s) => !s)}
                className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
                aria-expanded={showAdv}
              >
                <Settings2 size={13} /> Kết nối nâng cao
                <ChevronDown size={13} className={clsx('transition-transform', showAdv && 'rotate-180')} />
              </button>
            </div>

            {showAdv && (
              <div className="grid grid-cols-[1fr_96px] gap-3 animate-[fade-in_0.15s_ease-out]">
                <Field label="Máy chủ">
                  <Input value={host} onChange={(e) => setHost(e.target.value)} placeholder="mặc định" />
                </Field>
                <Field label="Cổng">
                  <Input value={port} onChange={(e) => setPort(e.target.value)} placeholder="mặc định" inputMode="numeric" />
                </Field>
                <p className="col-span-2 -mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                  Để trống để dùng máy chủ mặc định của cổng web.
                </p>
              </div>
            )}

            <button
              type="button"
              onClick={() => navigate('/demo')}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-600 dark:text-brand-400 hover:underline"
            >
              <FlaskConical size={13} />
              Dùng thử offline, không cần máy chủ
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
