import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  DoorOpen, GraduationCap, FlaskConical, Users,
  ArrowRight, Play, BarChart3, TrendingUp, Target, Percent, Sparkles,
} from 'lucide-react';
import { clsx } from 'clsx';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, parseQrec, blankAnswers, unescapeField, fmtTime, TOPICS, DIFF_LABELS, parseTopicReply, mergeTopicOptions } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Field, Input, Select, Modal } from '../components/ui';
import { toast } from 'sonner';
import AdminDashboardPage from './AdminDashboard';

const DIFFS = ['mixed', 'easy', 'medium', 'hard'];

function MiniStat({ icon: Icon, label, value, tone }) {
  return (
    <Card className="p-4 sm:p-5 flex items-center gap-3.5">
      <span className={clsx('w-11 h-11 shrink-0 rounded-xl flex items-center justify-center', tone)}>
        <Icon size={20} />
      </span>
      <span className="min-w-0">
        <span className="block text-2xl font-black text-slate-900 dark:text-white tabular-nums leading-tight">{value}</span>
        <span className="block text-xs font-semibold text-slate-500 dark:text-slate-400 truncate">{label}</span>
      </span>
    </Card>
  );
}

function PracticeSetupModal({ open, onClose, onStart, topicOptions = TOPICS }) {
  const [topic, setTopic] = useState('all');
  const [diff, setDiff] = useState('mixed');
  const [n, setN] = useState(10);
  const [minutes, setMinutes] = useState(10);
  const [err, setErr] = useState('');

  const submit = () => {
    const ni = parseInt(n, 10);
    const mi = parseInt(minutes, 10);
    if (!Number.isFinite(ni) || ni < 1 || ni > 100) { setErr('Số câu phải từ 1 đến 100.'); return; }
    if (!Number.isFinite(mi) || mi < 1 || mi > 240) { setErr('Thời gian phải từ 1 đến 240 phút.'); return; }
    setErr('');
    onStart(ni, mi * 60, diff, topic);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Luyện tập cá nhân"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button onClick={submit}><Play size={16} /> Bắt đầu luyện tập</Button>
        </>
      }
    >
      <div className="space-y-5">
        <p className="text-sm text-slate-500 dark:text-slate-400 -mt-1">
          Chọn chủ đề và độ khó — chấm điểm ngay khi nộp bài.
        </p>

      <p className="text-[13px] font-semibold text-slate-700 dark:text-slate-300 mb-2">Chủ đề</p>
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5" role="radiogroup" aria-label="Chủ đề">
        {topicOptions.map((t) => (
          <button
            key={t.value}
            type="button"
            role="radio"
            aria-checked={topic === t.value}
            onClick={() => setTopic(t.value)}
            className={clsx(
              'h-11 px-3 rounded-xl border-2 text-sm font-semibold text-left transition-colors truncate',
              topic === t.value
                ? 'border-brand-500 bg-brand-50 text-brand-800 dark:bg-brand-950/60 dark:text-brand-100'
                : 'border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:border-brand-300 dark:hover:border-brand-700'
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      <p className="text-[13px] font-semibold text-slate-700 dark:text-slate-300 mt-6 mb-2">Độ khó</p>
      <div className="grid grid-cols-4 p-1 rounded-xl bg-slate-200/70 dark:bg-slate-800" role="radiogroup" aria-label="Độ khó">
        {DIFFS.map((d) => (
          <button
            key={d}
            type="button"
            role="radio"
            aria-checked={diff === d}
            onClick={() => setDiff(d)}
            className={clsx(
              'h-9 rounded-lg text-sm font-semibold transition-all',
              diff === d
                ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
            )}
          >
            {DIFF_LABELS[d]}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-4 mt-5">
        <Field label="Số câu hỏi">
          <Select value={n} onChange={(e) => setN(e.target.value)}>
            {[5, 10, 15, 20, 30, 50].map((v) => <option key={v} value={v}>{v} câu</option>)}
          </Select>
        </Field>
        <Field label="Thời gian (phút)">
          <Input type="number" min={1} max={240} value={minutes} onChange={(e) => setMinutes(e.target.value)} />
        </Field>
      </div>

      {err && (
        <div role="alert" className="mt-4 px-3.5 py-2.5 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm font-medium">
          {err}
        </div>
      )}
      </div>
    </Modal>
  );
}

function UserDashboard() {
  const navigate = useNavigate();
  const { token, username, setExam, clearAuth } = useAppStore();
  const [stats, setStats] = useState(null);
  const [recent, setRecent] = useState(null);
  const [rooms, setRooms] = useState(null);
  const [practiceOpen, setPracticeOpen] = useState(false);
  const [topicOptions, setTopicOptions] = useState(TOPICS);

  useEffect(() => {
        net.request('STATS', buildCmd('STATS', token));
        net.request('HISTORY', buildCmd('HISTORY', token, 'all'));
        net.request('LIST_ROOMS', buildCmd('LIST_ROOMS', token, 'WAITING'));
        net.request('TOPICS', buildCmd('TOPICS', token));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useNetHandlers({
    onResponse: (payload, cmd) => {
      if (payload.startsWith('ERR|')) {
        toast.error(parseErr(payload).message);
        return;
      }
      const parts = payload.split('|');

      if (cmd === 'STATS' && parts[0] === 'OK' && parts.length >= 9) {
        const g = (i) => parseInt(parts[i], 10) || 0;
        const correct = g(3) + g(5) + g(7);
        const answered = g(4) + g(6) + g(8);
        setStats({
          attempts: g(1), avg: Math.round(g(2) / 100), correct,
          accuracy: answered > 0 ? Math.round((correct / answered) * 100) : 0,
        });
      } else if (cmd === 'HISTORY' && parts[0] === 'OK') {
        const list = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 6) {
            list.push({
              attId: parseInt(f[0], 10), ts: parseInt(f[1], 10), mode: f[2],
              name: unescapeField(f[3]), score: parseInt(f[4], 10), total: parseInt(f[5], 10),
            });
          }
        }
        list.sort((a, b) => b.ts - a.ts);
        setRecent(list);
      } else if (cmd === 'TOPICS' && parts[0] === 'OK') {
        setTopicOptions(mergeTopicOptions(parseTopicReply(payload)));
      } else if (cmd === 'LIST_ROOMS' && parts[0] === 'OK') {
        const list = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 7) {
            list.push({
              rid: parseInt(f[0], 10), name: unescapeField(f[1]), owner: f[2],
              status: f[3], n: parseInt(f[4], 10), members: parseInt(f[6], 10),
            });
          }
        }
        setRooms(list);
      } else if (cmd === 'PRACTICE' && parts[0] === 'OK' && parts[1] === 'PRACTICE') {
        const rid = parseInt(parts[2], 10);
        const n = parseInt(parts[3], 10);
        const sec = parseInt(parts[4], 10);
        const questions = parts.slice(5).map(parseQrec).filter(Boolean);
        setExam({ rid, n, sec, questions, answers: blankAnswers(n), mode: 'practice', flags: [] });
        navigate('/exam', { replace: true });
      } else if (cmd === 'LOGOUT') {
        clearAuth();
        navigate('/login', { replace: true });
      }
    },
    onEvent: () => {},
  });

  const startPractice = (n, sec, diff, topic) => {
    setPracticeOpen(false);
        net.request('PRACTICE', buildCmd('PRACTICE', token, n, sec, diff, topic));
  };

  const today = new Intl.DateTimeFormat('vi-VN', {
    weekday: 'long', day: 'numeric', month: 'numeric', year: 'numeric',
  }).format(new Date());

  const modeBadge = (mode) => mode === 'practice'
    ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
    : 'bg-brand-100 text-brand-700 dark:bg-brand-950 dark:text-brand-300';

  // nhóm số bài làm theo ngày trong 7 ngày gần nhất (gồm hôm nay) — ts server là epoch giây
  const weekActivity = [];
  for (let i = 6; i >= 0; i--) {
    const dayStart = new Date();
    dayStart.setHours(0, 0, 0, 0);
    dayStart.setDate(dayStart.getDate() - i);
    const lo = dayStart.getTime();
    const hi = lo + 86400000;
    const count = (recent || []).filter((h) => h.ts * 1000 >= lo && h.ts * 1000 < hi).length;
    weekActivity.push({
      key: dayStart.toISOString().slice(0, 10),
      count,
      isToday: i === 0,
      label: i === 0 ? 'Nay' : new Intl.DateTimeFormat('vi-VN', { weekday: 'short' }).format(dayStart),
      fullLabel: new Intl.DateTimeFormat('vi-VN', { weekday: 'long', day: 'numeric', month: 'numeric' }).format(dayStart),
    });
  }
  const weekActivityMax = Math.max(1, ...weekActivity.map((d) => d.count));

  return (
    <div className="space-y-4">
      {/* Hero band */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-700 via-brand-600 to-emerald-600 text-white px-5 sm:px-7 py-5 sm:py-6 shadow-lg">
        <div className="absolute -right-16 -top-20 w-72 h-72 rounded-full bg-white/10 blur-2xl pointer-events-none" />
        <div className="absolute -left-10 -bottom-24 w-64 h-64 rounded-full bg-emerald-400/20 blur-2xl pointer-events-none" />
        <div className="relative flex flex-wrap items-end justify-between gap-5">
          <div className="min-w-0">
            <p className="text-brand-100/90 text-[13px] font-semibold capitalize mb-1.5 flex items-center gap-1.5">
              <Sparkles size={14} /> {today}
            </p>
            <h1 className="text-2xl sm:text-[32px] font-extrabold tracking-tight leading-tight">
              Xin chào, {username}
            </h1>
            <p className="text-brand-50/90 text-sm sm:text-[15px] mt-2 max-w-lg leading-relaxed">
              {stats && stats.attempts > 0
                ? `Bạn đã làm ${stats.attempts} bài với điểm trung bình ${(stats.avg / 10).toFixed(1)}/10. Sẵn sàng cho buổi thi tiếp theo chưa?`
                : 'Tạo hoặc tham gia phòng thi để thi trực tuyến cùng mọi người, hoặc khởi động bằng một bài luyện tập.'}
            </p>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            <Button
              variant="secondary"
              onClick={() => setPracticeOpen(true)}
              className="!bg-white/15 !text-white !border-white/25 hover:!bg-white/25 backdrop-blur-sm"
            >
              <GraduationCap size={16} /> Luyện tập
            </Button>
            <Button
              onClick={() => navigate('/rooms')}
              className="!bg-white !text-brand-700 hover:!bg-brand-50 font-extrabold shadow-md"
              size="lg"
            >
              <DoorOpen size={17} /> Vào phòng thi
            </Button>
          </div>
        </div>
      </div>

      {/* Stat row */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        <MiniStat icon={BarChart3} label="Bài đã làm" value={stats ? stats.attempts : '–'} tone="bg-brand-100 text-brand-600 dark:bg-brand-950 dark:text-brand-400" />
        <MiniStat icon={TrendingUp} label="Điểm trung bình" value={stats ? (stats.avg / 10).toFixed(1) : '–'} tone="bg-emerald-100 text-emerald-600 dark:bg-emerald-950 dark:text-emerald-400" />
        <MiniStat icon={Target} label="Câu trả lời đúng" value={stats ? stats.correct : '–'} tone="bg-sky-100 text-sky-600 dark:bg-sky-950 dark:text-sky-400" />
        <MiniStat icon={Percent} label="Tỷ lệ đúng" value={stats ? `${stats.accuracy}%` : '–'} tone="bg-amber-100 text-amber-600 dark:bg-amber-950 dark:text-amber-400" />
      </div>

      {/* Main content: activity + quick actions */}
      <div className="grid lg:grid-cols-[1.6fr_1fr] gap-4 items-stretch">
        {/* Recent activity */}
        <Card className="p-4 sm:p-5 flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-extrabold text-slate-900 dark:text-white text-[17px]">Hoạt động gần đây</h3>
            <button onClick={() => navigate('/history')} className="text-xs font-bold text-brand-600 dark:text-brand-400 hover:underline inline-flex items-center gap-1">
              Xem tất cả <ArrowRight size={13} />
            </button>
          </div>
          {recent === null ? (
            <p className="text-sm text-slate-500 dark:text-slate-400 py-6 text-center">Đang tải…</p>
          ) : recent.length === 0 ? (
            <div className="py-10 text-center">
              <GraduationCap size={36} className="mx-auto text-slate-300 dark:text-slate-600 mb-3" />
              <p className="text-sm font-semibold text-slate-600 dark:text-slate-300">Chưa có bài làm nào</p>
              <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">Bài làm của bạn sẽ xuất hiện ở đây sau khi nộp.</p>
              <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">Hãy bắt đầu từ nút <b className="text-slate-500 dark:text-slate-300">Vào phòng thi</b> hoặc <b className="text-slate-500 dark:text-slate-300">Luyện tập</b> phía trên.</p>
            </div>
          ) : (
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {recent.slice(0, 7).map((h) => {
                const pct = h.total > 0 ? Math.round((h.score / h.total) * 100) : 0;
                return (
                  <li key={h.attId} className="py-3 flex items-center gap-3.5">
                    <span className={clsx(
                      'w-10 h-10 shrink-0 rounded-xl flex items-center justify-center font-black text-sm tabular-nums',
                      pct >= 70 ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                        : pct >= 50 ? 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                          : 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                    )}>
                      {(pct / 10).toFixed(1)}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block text-sm font-bold text-slate-800 dark:text-slate-100 truncate">
                        {h.mode === 'practice' || (h.name || '').startsWith('practice:')
                          ? 'Luyện tập cá nhân'
                          : (h.name || 'Thi phòng')}
                      </span>
                      <span className="flex items-center gap-2 mt-0.5">
                        <span className={clsx('text-[10px] font-bold px-1.5 py-0.5 rounded-md uppercase tracking-wide', modeBadge(h.mode))}>
                          {h.mode === 'practice' ? 'Luyện tập' : 'Thi phòng'}
                        </span>
                        <span className="text-xs text-slate-400">{fmtTime(h.ts)}</span>
                      </span>
                    </span>
                    <span className="text-sm font-extrabold tabular-nums text-slate-700 dark:text-slate-200 shrink-0">
                      {h.score}<span className="text-slate-400 font-semibold">/{h.total}</span>
                    </span>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        {/* Cột phải: thông tin trực quan riêng của tổng quan, không trùng trang Lịch sử */}
        <div className="space-y-3.5">
          {/* phòng đang chờ — dữ liệu trực tiếp từ server */}
          <Card className="p-4">
            <div className="flex items-center justify-between mb-3">
              <h4 className="text-[13px] font-extrabold text-slate-800 dark:text-slate-100">Phòng đang chờ</h4>
              <button onClick={() => navigate('/rooms')} className="text-[11px] font-bold text-brand-600 dark:text-brand-400 hover:underline inline-flex items-center gap-0.5">
                Vào sảnh <ArrowRight size={11} />
              </button>
            </div>
            {rooms === null ? (
              <p className="text-xs text-slate-400 py-2">Đang tải…</p>
            ) : rooms.length === 0 ? (
              <p className="text-xs text-slate-400 py-2 leading-relaxed">Chưa có phòng nào đang chờ. Tạo phòng mới ở sảnh để mời mọi người cùng thi.</p>
            ) : (
              <ul className="space-y-2">
                {rooms.slice(0, 4).map((r) => (
                  <li key={r.rid}>
                    <button
                      onClick={() => navigate('/rooms')}
                      className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-800/40 hover:border-brand-400 dark:hover:border-brand-600 hover:shadow-sm transition-all text-left"
                    >
                      <span className="w-8 h-8 shrink-0 rounded-lg bg-brand-100 dark:bg-brand-950 text-brand-600 dark:text-brand-400 flex items-center justify-center">
                        <DoorOpen size={15} />
                      </span>
                      <span className="flex-1 min-w-0">
                        <span className="block text-[13px] font-bold text-slate-800 dark:text-slate-100 truncate">{r.name}</span>
                        <span className="block text-[11px] text-slate-400 truncate">{r.owner} • {r.n} câu</span>
                      </span>
                      <span className="shrink-0 inline-flex items-center gap-1 text-[11px] font-bold tabular-nums text-slate-500 dark:text-slate-400">
                        <Users size={12} /> {r.members}/50
                      </span>
                    </button>
                  </li>
                ))}
                {rooms.length > 4 && (
                  <li className="text-center">
                    <button onClick={() => navigate('/rooms')} className="text-[11px] font-bold text-brand-600 dark:text-brand-400 hover:underline">
                      +{rooms.length - 4} phòng khác
                    </button>
                  </li>
                )}
              </ul>
            )}
          </Card>

          {/* hoạt động 7 ngày — số bài làm mỗi ngày, riêng của tổng quan */}
          <Card className="p-4">
            <h4 className="text-[13px] font-extrabold text-slate-800 dark:text-slate-100 mb-3">Hoạt động 7 ngày qua</h4>
            {recent === null ? (
              <p className="text-xs text-slate-400 py-2">Đang tải…</p>
            ) : (
              <div>
                <div className="flex items-end gap-2 h-20">
                  {weekActivity.map((d) => (
                    <div key={d.key} className="flex-1 flex flex-col items-center justify-end gap-1 h-full">
                      {d.count > 0 && (
                        <span className="text-[10px] font-extrabold tabular-nums text-brand-600 dark:text-brand-400 leading-none">{d.count}</span>
                      )}
                      <span
                        title={`${d.fullLabel}: ${d.count} bài`}
                        className={clsx(
                          'w-full rounded-t-md transition-all duration-500',
                          d.count > 0 ? 'bg-brand-500 dark:bg-brand-400 min-h-[6px]' : 'bg-slate-200 dark:bg-slate-700 min-h-[4px]'
                        )}
                        style={{ height: d.count > 0 ? `${Math.max((d.count / weekActivityMax) * 100, 12)}%` : '4%' }}
                      />
                    </div>
                  ))}
                </div>
                <div className="flex gap-2 mt-1.5">
                  {weekActivity.map((d) => (
                    <span key={d.key} className={clsx('flex-1 text-center text-[9px] font-bold uppercase tracking-wide', d.isToday ? 'text-brand-600 dark:text-brand-400' : 'text-slate-400')}>
                      {d.label}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </Card>

          {/* phong độ gần đây — % điểm 10 bài gần nhất, cột màu theo ngưỡng */}
          <Card className="p-4">
            <div className="flex items-center justify-between mb-3">
              <h4 className="text-[13px] font-extrabold text-slate-800 dark:text-slate-100">Phong độ gần đây</h4>
              {recent && recent.length > 0 && (() => {
                const shown = recent.slice(0, 10);
                const avg = Math.round(shown.reduce((s, h) => s + (h.total > 0 ? (h.score / h.total) * 100 : 0), 0) / shown.length);
                return <span className="text-xs font-bold text-slate-500 dark:text-slate-400 tabular-nums">TB {(avg / 10).toFixed(1)} • {shown.length} bài</span>;
              })()}
            </div>
            {recent && recent.length > 0 ? (
              <div>
                <div className="flex items-end gap-1.5 h-24">
                  {recent.slice(0, 10).reverse().map((h) => {
                    const pct = h.total > 0 ? Math.round((h.score / h.total) * 100) : 0;
                    return (
                      <div
                        key={h.attId}
                        title={`${h.mode === 'practice' ? 'Luyện tập' : (h.name || 'Thi phòng')} — ${h.score}/${h.total} (${(pct / 10).toFixed(1)})`}
                        className="flex-1 flex flex-col items-center justify-end gap-0.5 h-full min-w-0"
                      >
                        <span className={clsx('text-[9px] font-extrabold tabular-nums leading-none', pct >= 70 ? 'text-emerald-600 dark:text-emerald-400' : pct >= 50 ? 'text-amber-600 dark:text-amber-400' : 'text-rose-600 dark:text-rose-400')}>{(pct / 10).toFixed(1)}</span>
                        <div
                          className={clsx(
                            'w-full rounded-t-md transition-all duration-500 min-h-[4px] hover:opacity-80',
                            pct >= 70 ? 'bg-emerald-500' : pct >= 50 ? 'bg-amber-400' : 'bg-rose-400'
                          )}
                          style={{ height: `${Math.max(pct, 4)}%` }}
                        />
                      </div>
                    );
                  })}
                </div>
                <div className="flex gap-1.5 mt-1">
                  {recent.slice(0, 10).reverse().map((h) => {
                    const d = new Date(h.ts * 1000);
                    return (
                      <span key={h.attId} className="flex-1 text-center text-[8px] font-semibold text-slate-400 tabular-nums leading-none">
                        {d.getDate()}/{d.getMonth() + 1}
                      </span>
                    );
                  })}
                </div>
                <div className="flex items-center gap-3 mt-2 text-[10px] font-semibold text-slate-400">
                  <span className="inline-flex items-center gap-1"><i className="w-2 h-2 rounded-sm bg-emerald-500 inline-block" /> ≥7.0 tốt</span>
                  <span className="inline-flex items-center gap-1"><i className="w-2 h-2 rounded-sm bg-amber-400 inline-block" /> 5.0–6.9</span>
                  <span className="inline-flex items-center gap-1"><i className="w-2 h-2 rounded-sm bg-rose-400 inline-block" /> &lt;5.0</span>
                </div>
              </div>
            ) : (
              <div className="h-24 flex flex-col items-center justify-center text-center">
                <p className="text-xs text-slate-400">Chưa có dữ liệu — làm bài đầu tiên để xem phong độ.</p>
              </div>
            )}
          </Card>

          <button
            onClick={() => navigate('/demo')}
            className="inline-flex items-center gap-2 px-1 pt-1 text-xs font-semibold text-slate-400 hover:text-brand-600 dark:hover:text-brand-400"
          >
            <FlaskConical size={13} /> Thử giao diện làm bài ngoại tuyến
          </button>
        </div>
      </div>

      <PracticeSetupModal open={practiceOpen} onClose={() => setPracticeOpen(false)} onStart={startPractice} topicOptions={topicOptions} />
    </div>
  );
}

// admin chỉ quản lý — có bảng điều khiển riêng, không có luyện tập/phòng thi cá nhân
export default function DashboardPage() {
  const role = useAppStore((s) => s.role);
  return role === 'admin' ? <AdminDashboardPage /> : <UserDashboard />;
}
