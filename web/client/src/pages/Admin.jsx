import { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Plus, Trash2, Pencil, Search, BookOpen, BarChart3, Loader2, X, ShieldCheck,
} from 'lucide-react';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, unescapeField, OPT_LABELS, DIFF_LABELS } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Badge, Modal, Field, Input, Select, Textarea, PageHeader, EmptyState } from '../components/ui';
import { clsx } from 'clsx';
import { toast } from 'sonner';

function QuestionFormModal({ open, onClose, onSubmit, initial }) {
  // initial=null => thêm mới; có initial => sửa, điền sẵn dữ liệu (remount theo key)
  const editing = !!initial;
  const [content, setContent] = useState(initial?.content || '');
  const [opts, setOpts] = useState(initial?.opts || ['', '', '', '']);
  const [correct, setCorrect] = useState(initial?.correct ?? 0);
  const [difficulty, setDifficulty] = useState(initial?.difficulty || 'medium');
  const [topic, setTopic] = useState(initial?.topic || '');
  const [explanation, setExplanation] = useState(initial?.explanation || '');
  const [err, setErr] = useState('');

  const submit = () => {
    if (!content.trim()) { setErr('Vui lòng nhập nội dung câu hỏi.'); return; }
    if (opts.some((o) => !o.trim())) { setErr('Vui lòng nhập đủ 4 đáp án.'); return; }
    if (!topic.trim()) { setErr('Vui lòng nhập chủ đề.'); return; }
    onSubmit({
      qid: initial?.qid,
      content: content.trim(),
      opts: opts.map((o) => o.trim()),
      correct, difficulty, topic: topic.trim(), explanation: explanation.trim(),
    });
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={editing ? `Sửa câu hỏi #${initial.qid}` : 'Thêm câu hỏi mới'}
      wide
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button onClick={submit}>
            {editing ? <><Pencil size={15} /> Lưu thay đổi</> : <><Plus size={16} /> Thêm câu hỏi</>}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {editing && (
          <div className="flex items-start gap-2.5 px-3.5 py-2.5 rounded-xl bg-sky-50 dark:bg-sky-950/50 border border-sky-200 dark:border-sky-800 text-sky-800 dark:text-sky-200 text-[13px] leading-snug">
            <ShieldCheck size={16} className="shrink-0 mt-0.5" />
            <span>
              Đề thi luôn được chụp snapshot khi phát: thay đổi này <b>chỉ áp dụng cho đề tạo từ lúc lưu trở đi</b>.
              Phòng đang thi, bài đang làm dở và các bài đã chấm vẫn giữ nguyên nội dung, đáp án đúng và giải thích tại thời điểm thi.
            </span>
          </div>
        )}
        {err && <div className="px-3.5 py-2.5 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm font-medium">{err}</div>}
        <Field label="Nội dung câu hỏi">
          <Textarea value={content} onChange={(e) => setContent(e.target.value)} placeholder="Nhập nội dung câu hỏi…" rows={3} />
        </Field>
        <div className="grid sm:grid-cols-2 gap-4">
          {opts.map((o, i) => (
            <Field key={i} label={`Đáp án ${OPT_LABELS[i]}${correct === i ? ' ✓' : ''}`}>
              <div className="flex gap-2">
                <Input value={o} onChange={(e) => setOpts((p) => { const n = [...p]; n[i] = e.target.value; return n; })} placeholder={`Đáp án ${OPT_LABELS[i]}`} />
                <button
                  type="button"
                  onClick={() => setCorrect(i)}
                  className={clsx(
                    'shrink-0 px-3 rounded-xl text-xs font-bold border transition-colors',
                    correct === i
                      ? 'bg-emerald-600 text-white border-emerald-600'
                      : 'bg-white dark:bg-slate-800 text-slate-500 border-slate-300 dark:border-slate-600 hover:border-emerald-400'
                  )}
                  title="Đánh dấu là đáp án đúng"
                >
                  Đúng
                </button>
              </div>
            </Field>
          ))}
        </div>
        <div className="grid sm:grid-cols-3 gap-4">
          <Field label="Độ khó">
            <Select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="easy">Dễ</option>
              <option value="medium">Trung bình</option>
              <option value="hard">Khó</option>
            </Select>
          </Field>
          <Field label="Chủ đề">
            <Input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="VD: Toán, Lý…" />
          </Field>
          <Field label="Giải thích (tùy chọn)">
            <Input value={explanation} onChange={(e) => setExplanation(e.target.value)} placeholder="Giải thích đáp án" />
          </Field>
        </div>
      </div>
    </Modal>
  );
}

export default function AdminPage() {
  const navigate = useNavigate();
  const { token, role } = useAppStore();
  const [questions, setQuestions] = useState([]);
  const [stats, setStats] = useState(null);
  const [search, setSearch] = useState('');
  const [diffFilter, setDiffFilter] = useState('all');
  const [topicFilter, setTopicFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [addOpen, setAddOpen] = useState(false);
  const [editTarget, setEditTarget] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);

  useEffect(() => {
    if (role !== 'admin') navigate('/', { replace: true });
  }, [role, navigate]);

  const fetchQuestions = () => {
    setLoading(true);
        net.request('LIST_QUESTIONS', buildCmd('LIST_QUESTIONS', token));
  };

  const fetchStats = () => {
        net.request('STATS_ALL', buildCmd('STATS', token, 'ALL'));
  };

  useEffect(() => {
    fetchQuestions();
    fetchStats();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useNetHandlers({
    onResponse: (payload, cmd) => {
      if (payload.startsWith('ERR|')) {
        setLoading(false);
        toast.error(parseErr(payload).message);
        return;
      }
      const parts = payload.split('|');

      if (cmd === 'LIST_QUESTIONS' && parts[0] === 'OK') {
        setLoading(false);
        const list = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 5) {
            list.push({
              qid: parseInt(f[0], 10),
              content: unescapeField(f[1]),
              correct: parseInt(f[2], 10),
              difficulty: f[3],
              topic: unescapeField(f[4]),
              // server trả thêm 4 đáp án + giải thích (từ field 5) để form sửa điền sẵn
              opts: f.length >= 9 ? [unescapeField(f[5]), unescapeField(f[6]), unescapeField(f[7]), unescapeField(f[8])] : null,
              explanation: f.length >= 10 ? unescapeField(f[9]) : '',
            });
          }
        }
        setQuestions(list);
      } else if (cmd === 'ADD_QUESTION' && parts[0] === 'OK') {
        toast.success(`Đã thêm câu hỏi #${parts[1]}`);
        fetchQuestions();
      } else if (cmd === 'EDIT_QUESTION' && parts[0] === 'OK') {
        toast.success('Đã lưu thay đổi câu hỏi.');
        setEditTarget(null);
        fetchQuestions();
      } else if (cmd === 'DEL_QUESTION' && parts[0] === 'OK') {
        toast.success('Đã xóa câu hỏi.');
        setDeleteTarget(null);
        fetchQuestions();
      } else if (cmd === 'STATS_ALL' && parts[0] === 'OK') {
        setStats({
          attempts: parseInt(parts[1], 10),
          avg: parseInt(parts[2], 10) / 100,
          questions: questions.length,
        });
      }
    },
    onEvent: () => {},
  });

  const addQuestion = ({ content, opts, correct, difficulty, topic, explanation }) => {
    setAddOpen(false);
        net.request('ADD_QUESTION', buildCmd('ADD_QUESTION', token, content, ...opts, correct, difficulty, topic, explanation));
  };

  const editQuestion = ({ qid, content, opts, correct, difficulty, topic, explanation }) => {
        net.request('EDIT_QUESTION', buildCmd('EDIT_QUESTION', token, qid, content, ...opts, correct, difficulty, topic, explanation));
  };

  const delQuestion = (qid) => {
        net.request('DEL_QUESTION', buildCmd('DEL_QUESTION', token, qid));
  };

  const topics = useMemo(() => [...new Set(questions.map((q) => q.topic))].sort(), [questions]);

  const filtered = useMemo(() => {
    const s = search.trim().toLowerCase();
    return questions.filter((q) => {
      if (diffFilter !== 'all' && q.difficulty !== diffFilter) return false;
      if (topicFilter !== 'all' && q.topic !== topicFilter) return false;
      if (s && !q.content.toLowerCase().includes(s) && !q.topic.toLowerCase().includes(s)) return false;
      return true;
    });
  }, [questions, search, diffFilter, topicFilter]);

  const diffCount = useMemo(() => {
    const c = { easy: 0, medium: 0, hard: 0 };
    questions.forEach((q) => { if (c[q.difficulty] !== undefined) c[q.difficulty]++; });
    return c;
  }, [questions]);

  return (
    <div className="space-y-4">
      <PageHeader
        title="Quản trị ngân hàng câu hỏi"
        subtitle={`${questions.length} câu hỏi trong hệ thống`}
        actions={
          <Button onClick={() => setAddOpen(true)}>
            <Plus size={16} /> Thêm câu hỏi
          </Button>
        }
      />

      {/* Stats row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-4 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-brand-100 dark:bg-brand-950 text-brand-600 dark:text-brand-400 flex items-center justify-center"><BookOpen size={18} /></div>
          <div><p className="text-xl font-black text-slate-900 dark:text-white tabular-nums">{questions.length}</p><p className="text-xs text-slate-500">Tổng câu hỏi</p></div>
        </Card>
        <Card className="p-4 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-100 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400 flex items-center justify-center"><BookOpen size={18} /></div>
          <div><p className="text-xl font-black text-slate-900 dark:text-white tabular-nums">{diffCount.easy}</p><p className="text-xs text-slate-500">Câu dễ</p></div>
        </Card>
        <Card className="p-4 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-sky-100 dark:bg-sky-950 text-sky-600 dark:text-sky-400 flex items-center justify-center"><BookOpen size={18} /></div>
          <div><p className="text-xl font-black text-slate-900 dark:text-white tabular-nums">{diffCount.medium}</p><p className="text-xs text-slate-500">Câu trung bình</p></div>
        </Card>
        <Card className="p-4 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-rose-100 dark:bg-rose-950 text-rose-600 dark:text-rose-400 flex items-center justify-center"><BookOpen size={18} /></div>
          <div><p className="text-xl font-black text-slate-900 dark:text-white tabular-nums">{diffCount.hard}</p><p className="text-xs text-slate-500">Câu khó</p></div>
        </Card>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Tìm theo nội dung hoặc chủ đề…" className="pl-10" />
          </div>
          <Select value={diffFilter} onChange={(e) => setDiffFilter(e.target.value)} className="w-40">
            <option value="all">Mọi độ khó</option>
            <option value="easy">Dễ</option>
            <option value="medium">Trung bình</option>
            <option value="hard">Khó</option>
          </Select>
          <Select value={topicFilter} onChange={(e) => setTopicFilter(e.target.value)} className="w-44">
            <option value="all">Mọi chủ đề</option>
            {topics.map((t) => <option key={t} value={t}>{t}</option>)}
          </Select>
        </div>
      </Card>

      {/* Question list */}
      <Card className="overflow-hidden">
        {loading ? (
          <div className="p-10 flex items-center justify-center text-slate-400">
            <Loader2 size={22} className="animate-spin mr-2" /> Đang tải ngân hàng câu hỏi…
          </div>
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={<BookOpen size={40} />}
            title="Không có câu hỏi nào"
            desc={search || diffFilter !== 'all' || topicFilter !== 'all' ? 'Thử thay đổi bộ lọc hoặc từ khóa tìm kiếm.' : 'Hãy thêm câu hỏi đầu tiên.'}
            action={<Button onClick={() => setAddOpen(true)}><Plus size={16} /> Thêm câu hỏi</Button>}
          />
        ) : (
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {filtered.map((q) => (
              <div key={q.qid} className="px-4 py-3 flex items-start gap-3 hover:bg-slate-50/60 dark:hover:bg-slate-800/30 transition-colors">
                <div className="shrink-0 w-10 h-10 rounded-xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center text-xs font-extrabold text-slate-500 dark:text-slate-400">
                  #{q.qid}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-semibold text-slate-800 dark:text-slate-100 leading-snug">{q.content}</p>
                  <div className="flex items-center gap-2 mt-2 flex-wrap">
                    <Badge tone={q.difficulty === 'easy' ? 'green' : q.difficulty === 'medium' ? 'sky' : 'rose'}>
                      {DIFF_LABELS[q.difficulty] || q.difficulty}
                    </Badge>
                    <Badge tone="slate">{q.topic}</Badge>
                    <span className="text-xs text-emerald-600 dark:text-emerald-400 font-semibold">
                      Đáp án: {OPT_LABELS[q.correct]}
                    </span>
                  </div>
                </div>
                <div className="shrink-0 flex items-center gap-1">
                  <button
                    onClick={() => setEditTarget(q)}
                    disabled={!q.opts}
                    className="p-2 rounded-lg text-slate-400 hover:text-brand-600 hover:bg-brand-50 dark:hover:bg-brand-950/50 transition-colors disabled:opacity-40"
                    title="Sửa câu hỏi"
                  >
                    <Pencil size={17} />
                  </button>
                  <button
                    onClick={() => setDeleteTarget(q)}
                    className="p-2 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 transition-colors"
                    title="Xóa câu hỏi"
                  >
                    <Trash2 size={17} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      {addOpen && (
        <QuestionFormModal open onClose={() => setAddOpen(false)} onSubmit={addQuestion} initial={null} />
      )}
      {editTarget && (
        <QuestionFormModal
          key={editTarget.qid}
          open
          onClose={() => setEditTarget(null)}
          onSubmit={editQuestion}
          initial={editTarget}
        />
      )}

      {/* Delete confirm */}
      <Modal
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Xóa câu hỏi"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)}>Hủy</Button>
            <Button variant="danger" onClick={() => delQuestion(deleteTarget?.qid)}>
              <Trash2 size={15} /> Xóa
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Bạn có chắc chắn muốn xóa câu hỏi <b>#{deleteTarget?.qid}</b>? Hành động này không thể hoàn tác.
        </p>
        {deleteTarget && <p className="text-sm text-slate-500 dark:text-slate-400 mt-2 line-clamp-2">{deleteTarget.content}</p>}
      </Modal>
    </div>
  );
}
