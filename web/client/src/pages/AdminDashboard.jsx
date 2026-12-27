import { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldCheck, FileQuestion, DoorOpen, ClipboardCheck, Users, ArrowRight, Activity,
} from 'lucide-react';
import { clsx } from 'clsx';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, unescapeField, fmtTime, topicLabel, DIFF_LABELS } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Badge } from '../components/ui';
import { toast } from 'sonner';

const DAY_MS = 86400000;

function Kpi({ icon: Icon, label, value, sub, tone }) {
  return (
    <Card className="p-4 sm:p-5 flex items-center gap-3.5">
      <span className={clsx('w-11 h-11 shrink-0 rounded-xl flex items-center justify-center', tone)}>
        <Icon size={20} />
      </span>
      <span className="min-w-0">
        <span className="block text-2xl font-black text-slate-900 dark:text-white tabular-nums leading-tight">{value}</span>
        <span className="block text-xs font-semibold text-slate-500 dark:text-slate-400 truncate">{label}</span>
        {sub && <span className="block text-[11px] text-slate-400 dark:text-slate-500 truncate">{sub}</span>}
      </span>
    </Card>
  );
}

function BarRow({ label, value, max, suffix = '', color = 'bg-brand-500' }) {
  const pct = max > 0 ? Math.max((value / max) * 100, value > 0 ? 3 : 0) : 0;
  return (
    <div>
      <div className="flex items-baseline justify-between gap-2 mb-1">
        <span className="text-[13px] font-semibold text-slate-700 dark:text-slate-200 truncate">{label}</span>
        <span className="text-xs font-bold text-slate-500 dark:text-slate-400 tabular-nums shrink-0">{value}{suffix}</span>
      </div>
      <div className="h-2 rounded-full bg-slate-200/70 dark:bg-slate-800 overflow-hidden">
        <div className={clsx('h-full rounded-full transition-all duration-500', color)} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

function SectionTitle({ title, desc, action }) {
  return (
    <div className="flex items-start justify-between gap-3 mb-3.5">
      <div className="min-w-0">
        <h3 className="font-extrabold text-slate-900 dark:text-white text-[16px]">{title}</h3>
        {desc && <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">{desc}</p>}
      </div>
      {action}
    </div>
  );
}

export default function AdminDashboardPage() {
  const navigate = useNavigate();
  const { token, username } = useAppStore();
  const [stats, setStats] = useState(null);
  const [history, setHistory] = useState(null);
  const [rooms, setRooms] = useState(null);
  const [questions, setQuestions] = useState(null);

  useEffect(() => {
    net.request('STATS', buildCmd('STATS', token, 'ALL'));
    net.request('HISTORY', buildCmd('HISTORY', token, 'all', 'ALL'));
    net.request('LIST_ROOMS', buildCmd('LIST_ROOMS', token, 'ALL'));
    net.request('LIST_QUESTIONS', buildCmd('LIST_QUESTIONS', token));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useNetHandlers({
    onResponse: (payload, cmd) => {
      if (payload.startsWith('ERR|')) {
        toast.error(parseErr(payload).message);
        return;
      }
      const parts = payload.split('|');
      if (parts[0] !== 'OK') return;

      if (cmd === 'STATS' && parts.length >= 9) {
        const g = (i) => parseInt(parts[i], 10) || 0;
        setStats({
          attempts: g(1), avg: g(2) / 100,
          easy: { correct: g(3), total: g(4) },
          medium: { correct: g(5), total: g(6) },
          hard: { correct: g(7), total: g(8) },
        });
      } else if (cmd === 'HISTORY') {
        const list = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 7) {
            list.push({
              attId: parseInt(f[0], 10), ts: parseInt(f[1], 10), mode: f[2],
              name: unescapeField(f[3]), score: parseInt(f[4], 10), total: parseInt(f[5], 10),
              username: unescapeField(f[6]),
            });
          }
        }
        list.sort((a, b) => b.ts - a.ts);
        setHistory(list);
      } else if (cmd === 'LIST_ROOMS') {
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
      } else if (cmd === 'LIST_QUESTIONS') {
        const list = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 5) list.push({ difficulty: f[3], topic: unescapeField(f[4]) });
        }
        setQuestions(list);
      }
    },
    onEvent: () => {},
  });

  const today = new Intl.DateTimeFormat('vi-VN', {
    weekday: 'long', day: 'numeric', month: 'numeric', year: 'numeric',
  }).format(new Date());

  const roomCount = useMemo(() => {
    const c = { WAITING: 0, RUNNING: 0, FINISHED: 0 };
    (rooms || []).forEach((r) => { if (c[r.status] !== undefined) c[r.status] += 1; });
    return c;
  }, [rooms]);

  const activeRooms = useMemo(
    () => (rooms || []).filter((r) => r.status === 'RUNNING' || r.status === 'WAITING'),
    [rooms]
  );

  const examinees = useMemo(() => new Set((history || []).map((h) => h.username)).size, [history]);

  const bank = useMemo(() => {
    const diff = { easy: 0, medium: 0, hard: 0 };
    const topics = {};
    (questions || []).forEach((q) => {
      if (diff[q.difficulty] !== undefined) diff[q.difficulty] += 1;
      topics[q.topic] = (topics[q.topic] || 0) + 1;
    });
    const topicList = Object.entries(topics).sort((a, b) => b[1] - a[1]);
    return { diff, topicList };
  }, [questions]);

  const week = useMemo(() => {
    const days = [];
    for (let i = 6; i >= 0; i--) {
      const start = new Date();
      start.setHours(0, 0, 0, 0);
      start.setDate(start.getDate() - i);
      const lo = start.getTime();
      const count = (history || []).filter((h) => h.ts * 1000 >= lo && h.ts * 1000 < lo + DAY_MS).length;
      days.push({
        key: start.toISOString().slice(0, 10),
        count,
        isToday: i === 0,
        label: i === 0 ? 'Nay' : new Intl.DateTimeFormat('vi-VN', { weekday: 'short' }).format(start),
        fullLabel: new Intl.DateTimeFormat('vi-VN', { weekday: 'long', day: 'numeric', month: 'numeric' }).format(start),
      });
    }
    return days;
  }, [history]);
  const weekMax = Math.max(1, ...week.map((d) => d.count));

  const acc = (t) => (t && t.total > 0 ? Math.round((t.correct / t.total) * 100) : 0);
  const diffMax = Math.max(1, bank.diff.easy, bank.diff.medium, bank.diff.hard);
  const topicMax = Math.max(1, ...bank.topicList.map(([, n]) => n));
  const loaded = stats && history && rooms && questions;

  return (
    <div className="space-y-4">
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-700 via-brand-600 to-emerald-600 text-white px-5 sm:px-7 py-5 sm:py-6 shadow-lg">
        <div className="absolute -right-16 -top-20 w-72 h-72 rounded-full bg-white/10 blur-2xl pointer-events-none" />
        <div className="absolute -left-10 -bottom-24 w-64 h-64 rounded-full bg-emerald-400/20 blur-2xl pointer-events-none" />
        <div className="relative flex flex-wrap items-end justify-between gap-5">
          <div className="min-w-0">
            <p className="text-brand-100/90 text-[13px] font-semibold capitalize mb-1.5 flex items-center gap-1.5">
              <ShieldCheck size={14} /> {today}
            </p>
            <h1 className="text-2xl sm:text-[30px] font-extrabold tracking-tight leading-tight">Bảng điều khiển quản trị</h1>
            <p className="text-brand-50/90 text-sm sm:text-[15px] mt-2 max-w-xl leading-relaxed">
              Xin chào {username}. Theo dõi hoạt động thi cử của toàn hệ thống và quản lý ngân hàng câu hỏi.
            </p>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            <Button
              variant="secondary"
              onClick={() => navigate('/history')}
              className="!bg-white/15 !text-white !border-white/25 hover:!bg-white/25 backdrop-blur-sm"
            >
              <ClipboardCheck size={16} /> Kết quả thi
            </Button>
            <Button
              onClick={() => navigate('/admin')}
              className="!bg-white !text-brand-700 hover:!bg-brand-50 font-extrabold shadow-md"
              size="lg"
            >
              <FileQuestion size={17} /> Quản lý câu hỏi
            </Button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        <Kpi icon={FileQuestion} label="Câu hỏi trong ngân hàng" value={questions ? questions.length : '–'}
          sub={questions ? `${bank.topicList.length} chủ đề` : ''}
          tone="bg-brand-100 text-brand-600 dark:bg-brand-950 dark:text-brand-400" />
        <Kpi icon={DoorOpen} label="Phòng thi" value={rooms ? rooms.length : '–'}
          sub={rooms ? `${roomCount.RUNNING} đang thi · ${roomCount.WAITING} đang chờ` : ''}
          tone="bg-amber-100 text-amber-600 dark:bg-amber-950 dark:text-amber-400" />
        <Kpi icon={ClipboardCheck} label="Bài đã nộp" value={stats ? stats.attempts : '–'}
          sub={stats ? `điểm TB ${(stats.avg / 10).toFixed(1)}/10` : ''}
          tone="bg-emerald-100 text-emerald-600 dark:bg-emerald-950 dark:text-emerald-400" />
        <Kpi icon={Users} label="Thí sinh đã tham gia" value={history ? examinees : '–'}
          sub="có ít nhất một bài nộp"
          tone="bg-sky-100 text-sky-600 dark:bg-sky-950 dark:text-sky-400" />
      </div>

      <div className="grid lg:grid-cols-[1.4fr_1fr] gap-4 items-stretch">
        <Card className="p-4 sm:p-5">
          <SectionTitle
            title="Phòng đang hoạt động"
            desc="Các phòng đang chờ bắt đầu hoặc đang diễn ra."
            action={<Badge tone="brand">{activeRooms.length} phòng</Badge>}
          />
          {rooms === null ? (
            <p className="text-sm text-slate-400 py-4 text-center">Đang tải…</p>
          ) : activeRooms.length === 0 ? (
            <p className="text-sm text-slate-400 dark:text-slate-500 py-6 text-center">Hiện không có phòng nào đang hoạt động.</p>
          ) : (
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {activeRooms.slice(0, 6).map((r) => (
                <li key={r.rid} className="py-2.5 flex items-center gap-3">
                  <span className="min-w-0 flex-1">
                    <span className="block text-sm font-bold text-slate-800 dark:text-slate-100 truncate">{r.name}</span>
                    <span className="block text-[11px] text-slate-400 truncate">#{r.rid} · chủ phòng {r.owner} · {r.n} câu</span>
                  </span>
                  <span className="text-xs font-bold text-slate-500 dark:text-slate-400 tabular-nums shrink-0 inline-flex items-center gap-1">
                    <Users size={12} /> {r.members}
                  </span>
                  <Badge tone={r.status === 'RUNNING' ? 'green' : 'amber'} className="shrink-0">
                    {r.status === 'RUNNING' ? 'Đang thi' : 'Đang chờ'}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
          {rooms && activeRooms.length > 6 && (
            <p className="text-[11px] text-slate-400 text-center mt-2">+{activeRooms.length - 6} phòng khác</p>
          )}
        </Card>

        <Card className="p-4 sm:p-5">
          <SectionTitle
            title="Ngân hàng câu hỏi"
            desc="Phân bố theo độ khó — cần đủ cả ba mức để đề thi cân bằng."
            action={
              <button onClick={() => navigate('/admin')} className="text-xs font-bold text-brand-600 dark:text-brand-400 hover:underline inline-flex items-center gap-1 shrink-0">
                Quản lý <ArrowRight size={13} />
              </button>
            }
          />
          {questions === null ? (
            <p className="text-sm text-slate-400 py-4 text-center">Đang tải…</p>
          ) : (
            <div className="space-y-3">
              <BarRow label={DIFF_LABELS.easy} value={bank.diff.easy} max={diffMax} suffix=" câu" color="bg-emerald-500" />
              <BarRow label={DIFF_LABELS.medium} value={bank.diff.medium} max={diffMax} suffix=" câu" color="bg-amber-400" />
              <BarRow label={DIFF_LABELS.hard} value={bank.diff.hard} max={diffMax} suffix=" câu" color="bg-rose-400" />
              {bank.topicList.length > 0 && (
                <div className="pt-3 mt-1 border-t border-slate-100 dark:border-slate-800 space-y-3">
                  <p className="text-[11px] font-bold uppercase tracking-wide text-slate-400">Theo chủ đề</p>
                  {bank.topicList.slice(0, 5).map(([t, n]) => (
                    <BarRow key={t} label={topicLabel(t)} value={n} max={topicMax} suffix=" câu" />
                  ))}
                </div>
              )}
            </div>
          )}
        </Card>
      </div>

      <div className="grid lg:grid-cols-[1.4fr_1fr] gap-4 items-stretch">
        <Card className="p-4 sm:p-5">
          <SectionTitle
            title="Bài nộp gần đây"
            desc="Bài làm mới nhất của tất cả thí sinh."
            action={
              <button onClick={() => navigate('/history')} className="text-xs font-bold text-brand-600 dark:text-brand-400 hover:underline inline-flex items-center gap-1 shrink-0">
                Xem tất cả <ArrowRight size={13} />
              </button>
            }
          />
          {history === null ? (
            <p className="text-sm text-slate-400 py-4 text-center">Đang tải…</p>
          ) : history.length === 0 ? (
            <p className="text-sm text-slate-400 dark:text-slate-500 py-6 text-center">Chưa có bài nộp nào trong hệ thống.</p>
          ) : (
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {history.slice(0, 6).map((h) => {
                const pct = h.total > 0 ? Math.round((h.score / h.total) * 100) : 0;
                const practice = h.mode === 'practice' || (h.name || '').startsWith('practice:');
                return (
                  <li key={h.attId} className="py-2.5 flex items-center gap-3">
                    <span className={clsx(
                      'w-9 h-9 shrink-0 rounded-lg flex items-center justify-center font-black text-xs tabular-nums',
                      pct >= 70 ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                        : pct >= 50 ? 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                          : 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                    )}>
                      {(pct / 10).toFixed(1)}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block text-sm font-bold text-slate-800 dark:text-slate-100 truncate">
                        {h.username} <span className="font-medium text-slate-400">· {practice ? 'Luyện tập cá nhân' : h.name}</span>
                      </span>
                      <span className="block text-[11px] text-slate-400">{fmtTime(h.ts)}</span>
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

        <div className="space-y-4 flex flex-col">
          <Card className="p-4 sm:p-5">
            <SectionTitle title="Chất lượng đề theo độ khó" desc="Tỷ lệ thí sinh trả lời đúng. Mức quá thấp hoặc quá cao cho thấy câu hỏi cần xem lại." />
            {stats === null ? (
              <p className="text-sm text-slate-400 py-4 text-center">Đang tải…</p>
            ) : (
              <div className="space-y-3">
                <BarRow label={`${DIFF_LABELS.easy} (${stats.easy.total} lượt)`} value={acc(stats.easy)} max={100} suffix="%" color="bg-emerald-500" />
                <BarRow label={`${DIFF_LABELS.medium} (${stats.medium.total} lượt)`} value={acc(stats.medium)} max={100} suffix="%" color="bg-amber-400" />
                <BarRow label={`${DIFF_LABELS.hard} (${stats.hard.total} lượt)`} value={acc(stats.hard)} max={100} suffix="%" color="bg-rose-400" />
              </div>
            )}
          </Card>

          <Card className="p-4 sm:p-5 flex-1">
            <SectionTitle title="Bài nộp 7 ngày qua" />
            {history === null ? (
              <p className="text-sm text-slate-400 py-4 text-center">Đang tải…</p>
            ) : (
              <div>
                <div className="flex items-end gap-2 h-20">
                  {week.map((d) => (
                    <div key={d.key} className="flex-1 flex flex-col items-center justify-end gap-1 h-full">
                      {d.count > 0 && <span className="text-[10px] font-extrabold tabular-nums text-brand-600 dark:text-brand-400 leading-none">{d.count}</span>}
                      <span
                        title={`${d.fullLabel}: ${d.count} bài`}
                        className={clsx('w-full rounded-t-md transition-all duration-500', d.count > 0 ? 'bg-brand-500 dark:bg-brand-400 min-h-[6px]' : 'bg-slate-200 dark:bg-slate-700 min-h-[4px]')}
                        style={{ height: d.count > 0 ? `${Math.max((d.count / weekMax) * 100, 12)}%` : '4%' }}
                      />
                    </div>
                  ))}
                </div>
                <div className="flex gap-2 mt-1.5">
                  {week.map((d) => (
                    <span key={d.key} className={clsx('flex-1 text-center text-[9px] font-bold uppercase tracking-wide', d.isToday ? 'text-brand-600 dark:text-brand-400' : 'text-slate-400')}>
                      {d.label}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </Card>
        </div>
      </div>

      {!loaded && (
        <p className="text-center text-xs text-slate-400 flex items-center justify-center gap-1.5">
          <Activity size={12} /> Đang đồng bộ dữ liệu hệ thống…
        </p>
      )}
    </div>
  );
}
