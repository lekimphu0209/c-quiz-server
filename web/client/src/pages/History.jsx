import { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  History as HistoryIcon, BarChart3, Eye, X, Loader2, TrendingUp, Target, Search, ChevronDown, ChevronRight, Trophy, Users,
} from 'lucide-react';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, fmtTime, fmtDuration, topicLabel, OPT_LABELS, DIFF_LABELS, unescapeField } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Badge, Modal, PageHeader, EmptyState, Select, Input } from '../components/ui';
import { clsx } from 'clsx';
import { toast } from 'sonner';

const MODE_FILTERS = [
  { key: 'all', label: 'Tất cả' },
  { key: 'room', label: 'Thi phòng' },
  { key: 'practice', label: 'Luyện tập' },
];

// timestamp rút gọn cho header nhóm: dd/mm HH:MM
const fmtShort = (ts) => {
  if (!ts) return '';
  const d = new Date(ts * 1000);
  const p = (n) => String(n).padStart(2, '0');
  return `${p(d.getDate())}/${p(d.getMonth() + 1)} ${p(d.getHours())}:${p(d.getMinutes())}`;
};

function StatCard({ icon: Icon, label, value, sub, tone = 'brand' }) {
  const tones = {
    brand: 'bg-brand-100 text-brand-600 dark:bg-brand-950 dark:text-brand-400',
    emerald: 'bg-emerald-100 text-emerald-600 dark:bg-emerald-950 dark:text-emerald-400',
    amber: 'bg-amber-100 text-amber-600 dark:bg-amber-950 dark:text-amber-400',
    sky: 'bg-sky-100 text-sky-600 dark:bg-sky-950 dark:text-sky-400',
  };
  return (
    <Card className="p-5">
      <div className="flex items-center gap-3">
        <div className={clsx('w-11 h-11 rounded-xl flex items-center justify-center', tones[tone])}>
          <Icon size={20} />
        </div>
        <div className="min-w-0">
          <p className="text-2xl font-black text-slate-900 dark:text-white tabular-nums leading-tight">{value}</p>
          <p className="text-xs text-slate-500 dark:text-slate-400 font-semibold truncate">{label}</p>
          {sub && <p className="text-[11px] text-slate-400 dark:text-slate-500">{sub}</p>}
        </div>
      </div>
    </Card>
  );
}

function AccPanel({ label, correct, total, tone }) {
  const pct = total > 0 ? Math.round((correct / total) * 100) : 0;
  const conf = {
    easy: {
      bar: 'bg-emerald-500',
      chip: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
    },
    medium: {
      bar: 'bg-sky-500',
      chip: 'bg-sky-100 text-sky-700 dark:bg-sky-950 dark:text-sky-300',
    },
    hard: {
      bar: 'bg-rose-500',
      chip: 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300',
    },
  }[tone];
  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-800/40 p-4 sm:p-5">
      <div className="flex items-center justify-between gap-2 mb-3">
        <span className={clsx('text-xs font-extrabold px-2 py-1 rounded-lg uppercase tracking-wide', conf.chip)}>{label}</span>
        <span className="text-2xl font-black tabular-nums text-slate-900 dark:text-white leading-none">
          {pct}<span className="text-sm font-bold text-slate-400">%</span>
        </span>
      </div>
      <div className="h-2.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden mb-2.5">
        <div className={clsx('h-full rounded-full transition-all duration-700', conf.bar)} style={{ width: `${pct}%` }} />
      </div>
      <p className="text-xs text-slate-500 dark:text-slate-400 tabular-nums">
        đúng <b className="text-slate-700 dark:text-slate-200">{correct}</b>/{total} câu
      </p>
    </div>
  );
}

export default function HistoryPage() {
  const navigate = useNavigate();
  const { token, role, username } = useAppStore();
  const [mode, setMode] = useState('all');
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState(null);
  const [detail, setDetail] = useState(null); // { attId, rows: [{qidx, chosen, correct, explanation}] }
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [roomFilter, setRoomFilter] = useState('all');
  const [userFilter, setUserFilter] = useState('');
  const [openGroups, setOpenGroups] = useState(() => new Set());
  const [ownedRooms, setOwnedRooms] = useState([]);
  const [showAllOwned, setShowAllOwned] = useState(false);
  const [roomResult, setRoomResult] = useState(null); // { rid, name, total, rows }
  const [resultLoading, setResultLoading] = useState(false);

  // admin xem thống kê toàn hệ thống (STATS|ALL — server chỉ cho phép role admin);
  // user thường vẫn xem thống kê cá nhân
  const statsScope = role === 'admin' ? 'ALL' : null;

  const fetchStats = () => {
        net.request('STATS', statsScope ? buildCmd('STATS', token, statsScope) : buildCmd('STATS', token));
  };

  const fetchHistory = () => {
    setLoading(true);
        net.request('HISTORY', statsScope ? buildCmd('HISTORY', token, mode, 'ALL') : buildCmd('HISTORY', token, mode));
  };

  const fetchOwnedRooms = () => {
    if (!username || role === 'admin') return;
        net.request('LIST_ROOMS', buildCmd('LIST_ROOMS', token, 'FINISHED', username));
  };

  useEffect(() => {
    fetchStats();
    fetchOwnedRooms();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    fetchHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode]);

  // socket rớt giữa chừng (server restart, đá phiên từ tab khác, mạng chập chờn)
  // làm request đang bay bị mất vĩnh viễn — refetch khi reconnect
  useEffect(() => net.on('state', (s) => {
    if (s === 'connected') {
      fetchStats();
      fetchHistory();
      fetchOwnedRooms();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [mode]);

  useNetHandlers({
    onResponse: (payload, cmd) => {
      if (payload.startsWith('ERR|')) {
        setLoading(false);
        setDetailLoading(false);
        toast.error(parseErr(payload).message);
        return;
      }
      const parts = payload.split('|');

      if (cmd === 'HISTORY' && parts[0] === 'OK') {
        setLoading(false);
        const list = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 6) {
            list.push({
              attId: parseInt(f[0], 10),
              ts: parseInt(f[1], 10),
              mode: f[2],
              name: unescapeField(f[3]),
              score: parseInt(f[4], 10),
              total: parseInt(f[5], 10),
              // field 7/8 chỉ có ở chế độ ALL (admin): username + rid của thí sinh/phòng
              username: f.length >= 7 ? unescapeField(f[6]) : '',
              rid: f.length >= 8 ? parseInt(f[7], 10) : 0,
            });
          }
        }
        setHistory(list);
      } else if (cmd === 'LIST_ROOMS' && parts[0] === 'OK') {
        const list = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 7) {
            list.push({
              rid: parseInt(f[0], 10),
              name: unescapeField(f[1]),
              owner: f[2],
              status: f[3],
              n: parseInt(f[4], 10),
              sec: parseInt(f[5], 10),
              members: parseInt(f[6], 10),
            });
          }
        }
        setOwnedRooms(list);
      } else if (cmd === 'ROOM_RESULT' && parts[0] === 'OK') {
        setResultLoading(false);
        const total = parseInt(parts[1], 10) || 0;
        const rows = [];
        for (let i = 2; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 5) {
            rows.push({
              rank: parseInt(f[0], 10),
              username: f[1],
              score: parseInt(f[2], 10),
              ts: parseInt(f[3], 10),
              attId: parseInt(f[4], 10),
            });
          }
        }
        setRoomResult((prev) => (prev ? { ...prev, total, rows } : prev));
      } else if (cmd === 'STATS' && parts[0] === 'OK' && parts.length >= 9) {
        const topics = [];
        // server packs topic stats into one comma-separated field: "c:2/8,net:1/10"
        if (parts.length > 9 && parts[9]) {
          for (const entry of parts[9].split(',')) {
            const kv = entry.split(':');
            const ratio = (kv[1] || '').split('/');
            if (kv[0] && ratio.length === 2) {
              topics.push({ topic: kv[0], correct: parseInt(ratio[0], 10) || 0, total: parseInt(ratio[1], 10) || 0 });
            }
          }
        }
        setStats({
          attempts: parseInt(parts[1], 10),
          avg: parseInt(parts[2], 10) / 100,
          easy: { correct: parseInt(parts[3], 10), total: parseInt(parts[4], 10) },
          medium: { correct: parseInt(parts[5], 10), total: parseInt(parts[6], 10) },
          hard: { correct: parseInt(parts[7], 10), total: parseInt(parts[8], 10) },
          topics,
        });
      } else if (cmd === 'HISTORY_DETAIL' && parts[0] === 'OK') {
        setDetailLoading(false);
        const rows = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 4) {
            rows.push({
              qidx: parseInt(f[0], 10),
              chosen: parseInt(f[1], 10),
              correct: parseInt(f[2], 10),
              explanation: f.slice(3).join(':'),
            });
          }
        }
        setDetail({ attId: detail?.attId, rows });
      }
    },
    onEvent: () => {},
  });

  const openDetail = (attId) => {
    setDetail({ attId, rows: null });
    setDetailLoading(true);
        net.request('HISTORY_DETAIL', buildCmd('HISTORY_DETAIL', token, attId));
  };

  const openRoomResult = (room) => {
    setRoomResult({ rid: room.rid, name: room.name, total: 0, rows: null });
    setResultLoading(true);
        net.request('ROOM_RESULT', buildCmd('ROOM_RESULT', token, room.rid));
  };

  const avg10 = stats ? (stats.avg / 10).toFixed(1) : '0.0';
  const totalCorrect = stats ? stats.easy.correct + stats.medium.correct + stats.hard.correct : 0;
  const totalQuestions = stats ? stats.easy.total + stats.medium.total + stats.hard.total : 0;
  const overallPct = totalQuestions > 0 ? Math.round((totalCorrect / totalQuestions) * 100) : 0;

  // ---- admin: nhóm lịch sử theo phòng (thi phòng) / theo thí sinh (luyện tập)
  const isAdminView = !!statsScope;

  // danh sách phòng distinct (theo rid — tên phòng có thể trùng nhau) để lọc
  const roomOptions = useMemo(() => {
    if (!isAdminView) return [];
    const map = new Map();
    for (const h of history) {
      if (h.mode !== 'room' || !h.rid) continue;
      if (!map.has(h.rid)) map.set(h.rid, { rid: h.rid, name: h.name, count: 0, latest: h.ts });
      const g = map.get(h.rid);
      g.count += 1;
      g.latest = Math.max(g.latest, h.ts);
    }
    return [...map.values()].sort((a, b) => b.latest - a.latest);
  }, [history, isAdminView]);

  const filteredHistory = useMemo(() => {
    const q = userFilter.trim().toLowerCase();
    return history.filter((h) => {
      // chọn một phòng cụ thể thì chỉ hiện đúng phòng đó (kể cả ẩn luyện tập)
      if (roomFilter !== 'all' && (h.mode !== 'room' || h.rid !== Number(roomFilter))) return false;
      if (q && !(h.username || '').toLowerCase().includes(q)) return false;
      return true;
    });
  }, [history, roomFilter, userFilter]);

  const groups = useMemo(() => {
    if (!isAdminView) return null;
    const map = new Map();
    for (const h of filteredHistory) {
      const key = h.mode === 'practice' ? `practice:${h.username}` : `room:${h.rid}`;
      if (!map.has(key)) map.set(key, []);
      map.get(key).push(h);
    }
    const list = [...map.entries()].map(([key, items]) => {
      const first = items[0];
      const isPractice = key.startsWith('practice:');
      const latest = Math.max(...items.map((i) => i.ts));
      const avg = items.reduce((s, i) => s + (i.total > 0 ? i.score / i.total : 0), 0) / items.length;
      return {
        key,
        name: isPractice ? `Luyện tập của ${first.username || '—'}` : `${first.name || 'Thi phòng'} #${first.rid}`,
        isPractice,
        items,
        latest,
        avg,
        count: items.length,
      };
    });
    list.sort((a, b) => b.latest - a.latest);
    return list;
  }, [filteredHistory, isAdminView]);

  // accordion: mặc định mở nhóm mới nhất, còn lại thu gọn để trang không bị dài
  useEffect(() => {
    if (!isAdminView || !groups || groups.length === 0) return;
    setOpenGroups((prev) => (prev.size > 0 ? prev : new Set([groups[0].key])));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [groups]);

  const toggleGroup = (key) => {
    setOpenGroups((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    });
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title={role === 'admin' ? 'Kết quả thi của thí sinh' : 'Lịch sử & Thống kê'}
        subtitle={role === 'admin' ? 'Theo dõi và rà soát bài làm của tất cả thí sinh' : 'Xem lại các bài đã làm và theo dõi tiến độ'}
      />

      {/* Stats */}
      {stats && (
        <div className="space-y-4">
          {statsScope && (
            <div className="flex items-center gap-2">
              <Badge tone="brand">Toàn hệ thống</Badge>
              <span className="text-xs text-slate-400 dark:text-slate-500">Thống kê và danh sách bài làm gộp của tất cả thí sinh.</span>
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <StatCard icon={BarChart3} label="Số bài đã làm" value={stats.attempts} tone="brand" sub="gồm thi phòng và luyện tập" />
            <StatCard icon={TrendingUp} label="Điểm trung bình" value={avg10} tone="emerald" sub="thang điểm 10, trung bình theo từng bài" />
            <StatCard icon={Target} label="Tỷ lệ trả lời đúng" value={`${overallPct}%`} tone="sky" sub={`${totalCorrect}/${totalQuestions} câu`} />
          </div>

          <Card className="p-4">
            <h3 className="font-extrabold text-slate-900 dark:text-white">Độ chính xác theo độ khó</h3>
            <p className="text-xs text-slate-400 dark:text-slate-500 mb-3">Tỷ lệ câu trả lời đúng ở từng mức độ khó — cho biết mức độ nào cần luyện thêm.</p>
            <div className="grid sm:grid-cols-3 gap-3">
              <AccPanel label="Dễ" correct={stats.easy.correct} total={stats.easy.total} tone="easy" />
              <AccPanel label="Trung bình" correct={stats.medium.correct} total={stats.medium.total} tone="medium" />
              <AccPanel label="Khó" correct={stats.hard.correct} total={stats.hard.total} tone="hard" />
            </div>
          </Card>

          {stats.topics.length > 0 && (
            <Card className="p-4">
              <h3 className="font-extrabold text-slate-900 dark:text-white">Độ chính xác theo chủ đề</h3>
              <p className="text-xs text-slate-400 dark:text-slate-500 mb-3">Tỷ lệ đúng và số câu đã làm của từng chủ đề, sắp xếp theo số câu nhiều nhất.</p>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {[...stats.topics].sort((a, b) => b.total - a.total).map((t) => {
                  const pct = t.total > 0 ? Math.round((t.correct / t.total) * 100) : 0;
                  return (
                    <div key={t.topic} className="flex items-center justify-between px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                      <span className="min-w-0">
                        <span className="block text-sm font-semibold text-slate-700 dark:text-slate-200 truncate">{topicLabel(t.topic)}</span>
                        <span className="block text-[11px] text-slate-400 dark:text-slate-500 tabular-nums">{t.correct}/{t.total} câu</span>
                      </span>
                      <Badge tone={pct >= 70 ? 'green' : pct >= 50 ? 'amber' : 'rose'}>{pct}%</Badge>
                    </div>
                  );
                })}
              </div>
            </Card>
          )}
        </div>
      )}

      {/* Phong do toi tao (da ket thuc) */}
      {ownedRooms.length > 0 && (
        <Card className="overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-800/40 flex items-center gap-2">
            <Trophy size={16} className="text-brand-500" />
            <h3 className="font-extrabold text-slate-900 dark:text-white">Phòng do tôi tạo</h3>
            <span className="text-xs text-slate-400 dark:text-slate-500">{ownedRooms.length} phòng đã kết thúc</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide border-b border-slate-100 dark:border-slate-800">
                  <th className="px-4 py-2">Phòng</th>
                  <th className="px-4 py-2 text-right">Số câu</th>
                  <th className="px-4 py-2 text-right">Thời gian</th>
                  <th className="px-4 py-2 text-right">Thí sinh</th>
                  <th className="px-4 py-2 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {(showAllOwned ? ownedRooms : ownedRooms.slice(0, 8)).map((r) => (
                  <tr key={r.rid} className="border-b border-slate-100 dark:border-slate-800 last:border-0 hover:bg-slate-50/60 dark:hover:bg-slate-800/30 transition-colors">
                    <td className="px-4 py-2.5 font-semibold text-slate-800 dark:text-slate-100">{r.name} <span className="text-xs text-slate-400 font-normal">#{r.rid}</span></td>
                    <td className="px-4 py-2.5 text-right tabular-nums text-slate-600 dark:text-slate-300">{r.n}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums text-slate-600 dark:text-slate-300">{fmtDuration(r.sec)}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums text-slate-600 dark:text-slate-300">{r.members}</td>
                    <td className="px-4 py-2.5 text-right">
                      <Button variant="ghost" size="sm" onClick={() => openRoomResult(r)}>
                        <Trophy size={15} /> Xem kết quả
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {ownedRooms.length > 8 && (
            <button
              onClick={() => setShowAllOwned((v) => !v)}
              className="w-full py-2.5 text-xs font-semibold text-brand-600 dark:text-brand-400 hover:bg-slate-50 dark:hover:bg-slate-800/40 border-t border-slate-100 dark:border-slate-800"
            >
              {showAllOwned ? 'Thu gọn' : `Xem tất cả ${ownedRooms.length} phòng`}
            </button>
          )}
        </Card>
      )}

      {/* History list */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 px-4 py-2.5 border-b border-slate-200 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-800/40">
          <div className="w-40 shrink-0">
            <Select value={mode} onChange={(e) => setMode(e.target.value)} aria-label="Loại bài">
              {MODE_FILTERS.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
            </Select>
          </div>
          {isAdminView && history.length > 0 && (
            <>
              {mode !== 'practice' && roomOptions.length > 0 && (
                <div className="w-64 shrink-0">
                  <Select value={roomFilter} onChange={(e) => setRoomFilter(e.target.value)}>
                    <option value="all">Tất cả phòng ({roomOptions.length})</option>
                    {roomOptions.map((r) => (
                      <option key={r.rid} value={r.rid}>{r.name} #{r.rid} — {r.count} bài</option>
                    ))}
                  </Select>
                </div>
              )}
              <div className="relative flex-1 min-w-[140px]">
                <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
                <Input
                  value={userFilter}
                  onChange={(e) => setUserFilter(e.target.value)}
                  placeholder="Tìm theo tên thí sinh…"
                  className="!pl-9"
                />
              </div>
              <span className="shrink-0 text-xs text-slate-400 dark:text-slate-500 tabular-nums whitespace-nowrap">
                {filteredHistory.length}/{history.length} bài
              </span>
            </>
          )}
        </div>
        {loading ? (
          <div className="p-10 flex items-center justify-center text-slate-400">
            <Loader2 size={22} className="animate-spin mr-2" /> Đang tải lịch sử…
          </div>
        ) : history.length === 0 ? (
          <EmptyState
            icon={<HistoryIcon size={40} />}
            title="Chưa có bài nào"
            desc={isAdminView
              ? 'Chưa có bài làm nào trong hệ thống.'
              : 'Hãy làm một bài luyện tập hoặc tham gia phòng thi để xem lịch sử tại đây.'}
            action={isAdminView ? undefined : <Button onClick={() => navigate('/')}>Về trang chủ</Button>}
          />
        ) : (
          <div>
            {isAdminView ? (
              groups.length === 0 ? (
                <EmptyState
                  icon={<Search size={36} />}
                  title="Không có kết quả"
                  desc="Không có bài làm nào khớp bộ lọc hiện tại."
                />
              ) : (
                <div className="divide-y divide-slate-200 dark:divide-slate-700">
                  {groups.map((g) => {
                    const open = openGroups.has(g.key);
                    return (
                    <div key={g.key}>
                      <button
                        onClick={() => toggleGroup(g.key)}
                        className="w-full flex items-center gap-3 px-4 py-2.5 bg-slate-50/80 dark:bg-slate-800/50 hover:bg-slate-100/80 dark:hover:bg-slate-800/70 transition-colors text-left"
                      >
                        {open ? <ChevronDown size={15} className="text-slate-400 shrink-0" /> : <ChevronRight size={15} className="text-slate-400 shrink-0" />}
                        <span className="text-sm font-extrabold text-slate-800 dark:text-slate-100 truncate min-w-0 flex-1">{g.name}</span>
                        <Badge tone={g.isPractice ? 'sky' : 'brand'} className="shrink-0">{g.isPractice ? 'Luyện tập' : 'Thi phòng'}</Badge>
                        <span className="shrink-0 w-16 text-right text-xs font-bold text-slate-500 dark:text-slate-400 tabular-nums whitespace-nowrap">{g.count} bài</span>
                        <span className={clsx(
                          'shrink-0 w-16 text-right text-xs font-extrabold tabular-nums whitespace-nowrap',
                          g.avg * 10 >= 7 ? 'text-emerald-600 dark:text-emerald-400' : g.avg * 10 >= 5 ? 'text-amber-600 dark:text-amber-400' : 'text-rose-600 dark:text-rose-400'
                        )}>TB {(g.avg * 10).toFixed(1)}</span>
                        <span className="shrink-0 w-24 text-right text-xs text-slate-400 dark:text-slate-500 tabular-nums whitespace-nowrap">{fmtShort(g.latest)}</span>
                      </button>
                      {open && (
                      <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                          <thead>
                            <tr className="text-left text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide border-b border-slate-100 dark:border-slate-800">
                              <th className="px-4 py-2">Thời gian</th>
                              <th className="px-4 py-2">Thí sinh</th>
                              <th className="px-4 py-2 text-right">Điểm</th>
                              <th className="px-4 py-2 text-right">Thao tác</th>
                            </tr>
                          </thead>
                          <tbody>
                            {g.items.map((h) => {
                              const pct = h.total > 0 ? Math.round((h.score / h.total) * 100) : 0;
                              return (
                                <tr key={h.attId} className="border-b border-slate-100 dark:border-slate-800 last:border-0 hover:bg-slate-50/60 dark:hover:bg-slate-800/30 transition-colors">
                                  <td className="px-4 py-2 text-slate-600 dark:text-slate-300 whitespace-nowrap">{fmtTime(h.ts)}</td>
                                  <td className="px-4 py-2">
                                    <span className="inline-flex items-center px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-xs font-bold text-slate-600 dark:text-slate-300">{h.username || '—'}</span>
                                  </td>
                                  <td className="px-4 py-2 text-right">
                                    <span className={clsx('font-bold tabular-nums', pct >= 70 ? 'text-brand-600 dark:text-brand-400' : pct >= 50 ? 'text-slate-700 dark:text-slate-200' : 'text-rose-600 dark:text-rose-400')}>
                                      {h.score}/{h.total}
                                    </span>
                                    <span className="text-xs text-slate-400 ml-1">({(pct / 10).toFixed(1)})</span>
                                  </td>
                                  <td className="px-4 py-2 text-right">
                                    <Button variant="ghost" size="sm" onClick={() => openDetail(h.attId)}>
                                      <Eye size={15} /> Chi tiết
                                    </Button>
                                  </td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                      )}
                    </div>
                    );
                  })}
                </div>
              )
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide border-b border-slate-200 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-800/40">
                      <th className="px-4 py-2.5">Thời gian</th>
                      <th className="px-4 py-2.5">Bài thi</th>
                      <th className="px-4 py-2.5">Loại</th>
                      <th className="px-4 py-2.5 text-right">Điểm</th>
                      <th className="px-4 py-2.5 text-right">Thao tác</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((h) => {
                      const pct = h.total > 0 ? Math.round((h.score / h.total) * 100) : 0;
                      return (
                        <tr key={h.attId} className="border-b border-slate-100 dark:border-slate-800 last:border-0 hover:bg-slate-50/60 dark:hover:bg-slate-800/30 transition-colors">
                          <td className="px-4 py-2.5 text-slate-600 dark:text-slate-300 whitespace-nowrap">{fmtTime(h.ts)}</td>
                          <td className="px-4 py-2.5 font-semibold text-slate-800 dark:text-slate-100">{h.name}</td>
                          <td className="px-4 py-2.5">
                            <Badge tone={h.mode === 'practice' ? 'sky' : 'brand'}>{h.mode === 'practice' ? 'Luyện tập' : 'Thi phòng'}</Badge>
                          </td>
                          <td className="px-4 py-2.5 text-right">
                            <span className={clsx('font-bold tabular-nums', pct >= 70 ? 'text-brand-600 dark:text-brand-400' : pct >= 50 ? 'text-slate-700 dark:text-slate-200' : 'text-rose-600 dark:text-rose-400')}>
                              {h.score}/{h.total}
                            </span>
                            <span className="text-xs text-slate-400 ml-1">({(pct / 10).toFixed(1)})</span>
                          </td>
                          <td className="px-4 py-2.5 text-right">
                            <Button variant="ghost" size="sm" onClick={() => openDetail(h.attId)}>
                              <Eye size={15} /> Chi tiết
                            </Button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </Card>

      {/* Room result modal */}
      <Modal
        open={!!roomResult}
        onClose={() => setRoomResult(null)}
        title={`Kết quả phòng ${roomResult?.name ?? ""}`}
        wide
      >
        {resultLoading || !roomResult?.rows ? (
          <div className="py-10 flex items-center justify-center text-slate-400">
            <Loader2 size={22} className="animate-spin mr-2" /> Đang tải kết quả…
          </div>
        ) : roomResult.rows.length === 0 ? (
          <EmptyState icon={<Users size={36} />} title="Chưa có thí sinh" desc="Phòng đã kết thúc mà không có bài làm nào." />
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide border-b border-slate-100 dark:border-slate-800">
                <th className="px-3 py-2">Hạng</th>
                <th className="px-3 py-2">Thí sinh</th>
                <th className="px-3 py-2 text-right">Điểm</th>
                <th className="px-3 py-2 text-right">Nộp lúc</th>
                <th className="px-3 py-2 text-right">Chi tiết</th>
              </tr>
            </thead>
            <tbody>
              {roomResult.rows.map((row) => (
                <tr key={row.attId} className="border-b border-slate-100 dark:border-slate-800 last:border-0">
                  <td className="px-3 py-2 font-bold tabular-nums text-slate-700 dark:text-slate-200">#{row.rank}</td>
                  <td className="px-3 py-2 font-semibold text-slate-800 dark:text-slate-100">{row.username}{row.username === username ? " (tôi)" : ""}</td>
                  <td className="px-3 py-2 text-right font-bold tabular-nums text-slate-800 dark:text-slate-100">
                    {row.score}/{roomResult.total}
                    <span className="text-xs text-slate-400 ml-1">({roomResult.total > 0 ? ((row.score / roomResult.total) * 10).toFixed(1) : "0.0"})</span>
                  </td>
                  <td className="px-3 py-2 text-right text-slate-500 dark:text-slate-400 tabular-nums">{row.ts > 0 ? fmtTime(row.ts) : "—"}</td>
                  <td className="px-3 py-2 text-right">
                    <Button variant="ghost" size="sm" onClick={() => openDetail(row.attId)}>
                      <Eye size={15} /> Chi tiết
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Modal>

      {/* Detail modal */}
      <Modal
        open={!!detail}
        onClose={() => setDetail(null)}
        title={`Chi tiết bài làm #${detail?.attId ?? ''}`}
        wide
      >
        {detailLoading || !detail?.rows ? (
          <div className="py-10 flex items-center justify-center text-slate-400">
            <Loader2 size={22} className="animate-spin mr-2" /> Đang tải chi tiết…
          </div>
        ) : (
          <div className="space-y-3">
            {detail.rows.map((r) => {
              const isCorrect = r.chosen === r.correct;
              const isSkipped = r.chosen === -1;
              return (
                <div key={r.qidx} className={clsx(
                  'rounded-xl border p-4',
                  isCorrect ? 'border-emerald-200 dark:border-emerald-800 bg-emerald-50/50 dark:bg-emerald-950/20' :
                  isSkipped ? 'border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/40' :
                  'border-rose-200 dark:border-rose-800 bg-rose-50/50 dark:bg-rose-950/20'
                )}>
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-xs font-extrabold text-slate-500 dark:text-slate-400">Câu {r.qidx}</span>
                    {isCorrect && <Badge tone="green">Đúng</Badge>}
                    {isSkipped && <Badge tone="slate">Bỏ qua</Badge>}
                    {!isCorrect && !isSkipped && <Badge tone="rose">Sai</Badge>}
                  </div>
                  <div className="text-sm space-y-1">
                    <p className="text-slate-700 dark:text-slate-200">
                      <span className="font-semibold text-slate-500 dark:text-slate-400">Bạn chọn: </span>
                      {isSkipped ? '—' : OPT_LABELS[r.chosen] ?? r.chosen}
                    </p>
                    <p className="text-slate-700 dark:text-slate-200">
                      <span className="font-semibold text-slate-500 dark:text-slate-400">Đáp án đúng: </span>
                      {OPT_LABELS[r.correct] ?? r.correct}
                    </p>
                    {r.explanation && (
                      <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 italic">{r.explanation}</p>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Modal>
    </div>
  );
}
