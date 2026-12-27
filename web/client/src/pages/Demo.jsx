import { useState, useEffect, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FlaskConical, Play, CheckCircle2, XCircle, ChevronLeft, ChevronRight,
  RotateCcw, Home, Send, Flag, Trophy, ArrowLeft,
} from 'lucide-react';
import { Card, Button, Field, Select, Badge } from '../components/ui';
import Countdown from '../components/Countdown';
import QuestionPalette from '../components/QuestionPalette';
import { pickQuestions, DEMO_QUESTIONS, DEMO_TOPICS } from '../demo/questions';
import { OPT_LABELS, DIFF_LABELS, TOPICS, topicLabel } from '../proto';
import { clsx } from 'clsx';

const DIFF_TONE = { easy: 'green', medium: 'sky', hard: 'rose' };

// ---------- Step 1: config ----------
function ConfigStep({ onStart, onBack }) {
  const [n, setN] = useState(10);
  const [sec, setSec] = useState(300);
  const [topic, setTopic] = useState('all');
  const [diff, setDiff] = useState('mixed');
  const available = useMemo(() => pickQuestions(99, topic, diff).length, [topic, diff]);
  const topicOptions = TOPICS.filter((t) => t.value === 'all' || DEMO_TOPICS.includes(t.value));
  return (
    <div className="max-w-xl mx-auto">
      <button onClick={onBack} className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-100 mb-6">
        <ArrowLeft size={16} /> Quay lại
      </button>
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br from-amber-500 to-orange-500 text-white shadow-lg shadow-amber-500/30 mb-4">
          <FlaskConical size={30} />
        </div>
        <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">Demo offline</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Làm bài ngay trên trình duyệt — không cần kết nối server. Dữ liệu chỉ nằm trong phiên này.
        </p>
      </div>
      <Card className="card-pad space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <Field label="Chủ đề">
            <Select value={topic} onChange={(e) => setTopic(e.target.value)}>
              {topicOptions.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
            </Select>
          </Field>
          <Field label="Độ khó">
            <Select value={diff} onChange={(e) => setDiff(e.target.value)}>
              {['mixed', 'easy', 'medium', 'hard'].map((d) => <option key={d} value={d}>{DIFF_LABELS[d]}</option>)}
            </Select>
          </Field>
        </div>
        <Field label="Số câu hỏi">
          <Select value={n} onChange={(e) => setN(parseInt(e.target.value, 10))}>
            {[5, 10, 15, 20].map((v) => <option key={v} value={v}>{v} câu</option>)}
          </Select>
        </Field>
        <Field label="Thời gian">
          <Select value={sec} onChange={(e) => setSec(parseInt(e.target.value, 10))}>
            <option value={120}>2 phút</option>
            <option value={300}>5 phút</option>
            <option value={600}>10 phút</option>
            <option value={900}>15 phút</option>
          </Select>
        </Field>
        <p className="text-xs text-slate-400 dark:text-slate-500">
          Có {available} / {DEMO_QUESTIONS.length} câu mẫu phù hợp với lựa chọn ({topicLabel(topic)}, {DIFF_LABELS[diff]}).
        </p>
        <Button onClick={() => onStart(n, sec, topic, diff)} size="lg" className="w-full" disabled={available === 0}>
          <Play size={17} /> Bắt đầu làm bài
        </Button>
      </Card>
    </div>
  );
}

// ---------- Step 2: exam ----------
function ExamStep({ questions, sec, onFinish, onExit }) {
  const [current, setCurrent] = useState(1);
  const [answers, setAnswers] = useState([-1]);
  const [flags, setFlags] = useState([]);
  const [locked, setLocked] = useState(false);
  const total = questions.length;

  useEffect(() => {
    setAnswers(new Array(total + 1).fill(-1));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [total]);

  const answeredCount = answers.filter((a) => a !== -1).length;
  const q = questions[current - 1];

  const selectOption = (i) => {
    if (locked) return;
    setAnswers((p) => { const n = [...p]; n[current] = i; return n; });
  };

  const toggleFlag = () => {
    setFlags((p) => p.includes(current) ? p.filter((f) => f !== current) : [...p, current]);
  };

  const finish = useCallback(() => {
    if (locked) return;
    setLocked(true);
    const score = answers.reduce((acc, a, i) => (i >= 1 && a === questions[i - 1]?._correct ? acc + 1 : acc), 0);
    onFinish({ score, total, answers: answers.slice(1) });
  }, [locked, answers, questions, total, onFinish]);

  useEffect(() => {
    const onKey = (e) => {
      if (locked) return;
      const k = e.key.toLowerCase();
      if (k >= 'a' && k <= 'd') selectOption(k.charCodeAt(0) - 97);
      else if (k >= '1' && k <= '4') selectOption(parseInt(k, 10) - 1);
      else if (e.key === 'ArrowLeft') setCurrent((c) => Math.max(1, c - 1));
      else if (e.key === 'ArrowRight') setCurrent((c) => Math.min(total, c + 1));
      else if (k === 'f') toggleFlag();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [locked, current, total]);

  return (
    <div className="min-h-screen flex flex-col">
      <div className="sticky top-0 z-20 bg-white/85 dark:bg-slate-900/85 backdrop-blur-md border-b border-slate-200/70 dark:border-slate-800 px-4 sm:px-6 py-3">
        <div className="max-w-7xl mx-auto flex items-center gap-3 flex-wrap">
          <Button variant="ghost" size="sm" onClick={() => { if (window.confirm('Thoát demo? Bài làm hiện tại sẽ không được lưu.')) onExit(); }}>
            <ArrowLeft size={15} /> Thoát
          </Button>
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-amber-600 dark:text-amber-400 bg-amber-100 dark:bg-amber-950 px-2.5 py-1 rounded-full">
            <FlaskConical size={12} /> DEMO OFFLINE
          </span>
          <div className="flex-1" />
          <Countdown seconds={sec} onTimeUp={finish} />
          <Button variant="success" onClick={finish} disabled={locked}>
            <Send size={15} /> Nộp bài
          </Button>
        </div>
      </div>

      <div className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 py-6 grid lg:grid-cols-[280px_1fr] gap-6">
        <Card className="card-pad h-fit lg:sticky lg:top-24">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-bold text-slate-900 dark:text-white text-sm">Ma trận câu hỏi</h3>
            <Badge tone="brand">{answeredCount}/{total}</Badge>
          </div>
          <QuestionPalette count={total} current={current} answers={answers} flags={flags} onSelect={setCurrent} />
          <button
            onClick={toggleFlag}
            className={clsx(
              'mt-4 w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold border transition-colors',
              flags.includes(current)
                ? 'bg-amber-50 text-amber-700 border-amber-300 dark:bg-amber-950 dark:text-amber-300 dark:border-amber-700'
                : 'bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300 border-slate-200 dark:border-slate-700 hover:border-amber-400'
            )}
          >
            <Flag size={14} className={flags.includes(current) ? 'fill-amber-400 text-amber-500' : ''} />
            {flags.includes(current) ? 'Bỏ đánh dấu' : 'Đánh dấu xem lại'}
          </button>
        </Card>

        <Card className="card-pad">
          <div className="flex items-center gap-3 flex-wrap mb-5">
            <h2 className="text-lg font-extrabold text-slate-900 dark:text-white">Câu {current} <span className="text-slate-400 font-semibold">/ {total}</span></h2>
            <Badge tone={DIFF_TONE[q?.difficulty] || 'slate'}>{DIFF_LABELS[q?.difficulty] || q?.difficulty}</Badge>
            <div className="flex-1" />
            <span className="text-sm text-slate-500 dark:text-slate-400">Đã làm: <b className="text-brand-600 dark:text-brand-400">{answeredCount}/{total}</b></span>
          </div>

          <div className="bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 rounded-xl p-5 mb-5">
            <p className="text-[15px] font-semibold text-slate-800 dark:text-slate-100 leading-relaxed">{q?.content}</p>
          </div>

          <div className="space-y-3">
            {OPT_LABELS.map((letter, i) => {
              const selected = answers[current] === i;
              return (
                <button
                  key={i}
                  onClick={() => selectOption(i)}
                  disabled={locked}
                  className={clsx(
                    'w-full text-left flex items-start gap-4 px-4 py-4 rounded-2xl border-2 transition-all duration-150',
                    'focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2',
                    selected
                      ? 'border-brand-500 bg-brand-50 dark:bg-brand-950/50 text-brand-900 dark:text-brand-100 shadow-card'
                      : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 hover:border-brand-300 dark:hover:border-brand-700 hover:bg-brand-50/50 dark:hover:bg-brand-950/30',
                    locked && 'opacity-70 cursor-default'
                  )}
                >
                  <span className={clsx(
                    'shrink-0 w-8 h-8 rounded-lg flex items-center justify-center text-sm font-extrabold border-2 transition-colors',
                    selected ? 'border-brand-500 bg-brand-500 text-white' : 'border-slate-300 dark:border-slate-600 text-slate-500 dark:text-slate-400'
                  )}>
                    {letter}
                  </span>
                  <span className="pt-1 text-[15px] font-medium leading-relaxed">{q?.[`opt_${'abcd'[i]}`]}</span>
                  {selected && <CheckCircle2 size={18} className="ml-auto mt-1 text-brand-500 shrink-0" />}
                </button>
              );
            })}
          </div>

          <div className="flex items-center justify-between mt-6 pt-5 border-t border-slate-200 dark:border-slate-700">
            <Button variant="secondary" onClick={() => setCurrent((c) => Math.max(1, c - 1))} disabled={current <= 1}>
              <ChevronLeft size={16} /> Câu trước
            </Button>
            <Button variant="secondary" onClick={() => setCurrent((c) => Math.min(total, c + 1))} disabled={current >= total}>
              Câu sau <ChevronRight size={16} />
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
}

// ---------- Step 3: result ----------
function ResultStep({ result, questions, onRestart, onHome }) {
  const [showReview, setShowReview] = useState(false);
  const pct = result.total > 0 ? Math.round((result.score / result.total) * 100) : 0;
  const tone = pct >= 70 ? 'text-brand-600 dark:text-brand-400' : pct >= 50 ? 'text-slate-700 dark:text-slate-200' : 'text-rose-600 dark:text-rose-400';

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <Card className="p-8 text-center">
        <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-amber-100 dark:bg-amber-950 text-amber-600 dark:text-amber-400 mb-4">
          <Trophy size={26} />
        </div>
        <p className="text-sm text-slate-500 dark:text-slate-400 font-semibold mb-1">Kết quả demo</p>
        <p className={clsx('text-5xl font-black tabular-nums', tone)}>{(pct / 10).toFixed(1)}<span className="text-2xl font-bold text-slate-400 dark:text-slate-500">/10</span></p>
        <p className="text-slate-600 dark:text-slate-300 mt-2 font-semibold">{result.score}/{result.total} câu đúng</p>
        <div className="flex justify-center gap-3 mt-6">
          <Button onClick={onRestart}><RotateCcw size={16} /> Làm lại</Button>
          <Button variant="secondary" onClick={onHome}><Home size={16} /> Về trang chủ</Button>
        </div>
      </Card>

      <Card className="p-5">
        <button onClick={() => setShowReview((s) => !s)} className="w-full flex items-center justify-between font-extrabold text-slate-900 dark:text-white">
          <span>Xem lại đáp án ({questions.length} câu)</span>
          <span className="text-sm text-brand-600 dark:text-brand-400">{showReview ? 'Thu gọn' : 'Mở rộng'}</span>
        </button>
        {showReview && (
          <div className="mt-4 space-y-3">
            {questions.map((q, i) => {
              const chosen = result.answers[i];
              const isCorrect = chosen === q._correct;
              return (
                <div key={q.qid} className={clsx('rounded-xl border p-4', isCorrect ? 'border-emerald-200 dark:border-emerald-800 bg-emerald-50/50 dark:bg-emerald-950/20' : 'border-rose-200 dark:border-rose-800 bg-rose-50/50 dark:bg-rose-950/20')}>
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-xs font-extrabold text-slate-500">Câu {i + 1}</span>
                    {isCorrect ? <Badge tone="green"><CheckCircle2 size={11} /> Đúng</Badge> : <Badge tone="rose"><XCircle size={11} /> Sai</Badge>}
                  </div>
                  <p className="text-sm font-semibold text-slate-800 dark:text-slate-100 mb-2">{q.content}</p>
                  <div className="text-xs space-y-1">
                    {OPT_LABELS.map((L, oi) => {
                      const key = `opt_${'abcd'[oi]}`;
                      const isChosen = chosen === oi;
                      const isRight = q._correct === oi;
                      return (
                        <p key={oi} className={clsx(
                          'px-2 py-1 rounded',
                          isRight && 'bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-200 font-bold',
                          isChosen && !isRight && 'bg-rose-100 dark:bg-rose-950 text-rose-800 dark:text-rose-200 line-through'
                        )}>
                          {L}. {q[key]}
                        </p>
                      );
                    })}
                  </div>
                  {q._expl && <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 italic">{q._expl}</p>}
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}

// ---------- Root ----------
export default function DemoPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState('config');
  const [questions, setQuestions] = useState([]);
  const [sec, setSec] = useState(300);
  const [result, setResult] = useState(null);

  const start = (n, s, topic, diff) => {
    setQuestions(pickQuestions(n, topic, diff));
    setSec(s);
    setResult(null);
    setStep('exam');
  };

  const finish = (res) => {
    setResult(res);
    setStep('result');
  };

  const goBack = () => navigate(window.history.length > 1 ? -1 : '/login');

  const restart = () => {
    setResult(null);
    setQuestions([]);
    setStep('config');
  };

  return (
    <div className="min-h-screen">
      {step === 'config' && <div className="pt-8 pb-10 px-4"><ConfigStep onStart={start} onBack={goBack} /></div>}
      {step === 'exam' && <ExamStep questions={questions} sec={sec} onFinish={finish} onExit={restart} />}
      {step === 'result' && <div className="pt-10 px-4"><ResultStep result={result} questions={questions} onRestart={restart} onHome={() => navigate('/')} /></div>}
    </div>
  );
}
