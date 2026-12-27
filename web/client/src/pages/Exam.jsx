import { useState, useEffect, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ChevronLeft, ChevronRight, Flag, Send, CheckCircle2, AlertTriangle,
} from 'lucide-react';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, OPT_LABELS, DIFF_LABELS } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Badge, Modal } from '../components/ui';
import Countdown from '../components/Countdown';
import QuestionPalette from '../components/QuestionPalette';
import { clsx } from 'clsx';
import { toast } from 'sonner';

const DIFF_TONE = { easy: 'green', medium: 'sky', hard: 'rose' };

export default function ExamPage() {
  const navigate = useNavigate();
  const { token, exam, setExam, setResult, roomName, clearRoom } = useAppStore();
  const [current, setCurrent] = useState(1);
  const [submitOpen, setSubmitOpen] = useState(false);
  const [locked, setLocked] = useState(false);

  const questions = exam?.questions || [];
  const total = exam?.n || questions.length;
  const answers = exam?.answers || [];
  const flags = exam?.flags || [];
  const mode = exam?.mode || 'room';
  const rid = exam?.rid || 0;

  useEffect(() => {
    if (!exam || !questions.length) navigate('/', { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [exam]);

  const answeredCount = useMemo(
    () => answers.filter((a) => a !== undefined && a !== -1).length,
    [answers]
  );

  const setAnswer = useCallback((qidx, opt) => {
    setExam((prev) => {
      if (!prev) return prev;
      const next = [...prev.answers];
      next[qidx] = opt;
      return { ...prev, answers: next };
    });
  }, [setExam]);

  const toggleFlag = useCallback(() => {
    setExam((prev) => {
      if (!prev) return prev;
      const has = prev.flags.includes(current);
      const flags = has ? prev.flags.filter((f) => f !== current) : [...prev.flags, current];
      return { ...prev, flags };
    });
  }, [setExam, current]);

  const selectOption = useCallback((optIdx) => {
    if (locked) return;
    setAnswer(current, optIdx);
    net.request(buildCmd('ANSWER', token, rid, current, optIdx));
  }, [locked, current, rid, token, setAnswer]);

  const doSubmit = useCallback(() => {
    setSubmitOpen(false);
    setLocked(true);
    const cmdName = mode === 'practice' ? 'PRACTICE_SUBMIT' : 'SUBMIT';
        net.request(cmdName, buildCmd(cmdName, token, rid));
  }, [mode, token, rid]);

  const onTimeUp = useCallback(() => {
    if (locked) return;
    toast.warning('Hết giờ! Hệ thống sẽ tự động nộp bài…');
    doSubmit();
  }, [locked, doSubmit]);

  // Keyboard shortcuts
  useEffect(() => {
    const onKey = (e) => {
      if (locked || submitOpen) return;
      const k = e.key.toLowerCase();
      if (k >= 'a' && k <= 'd') selectOption(k.charCodeAt(0) - 97);
      else if (k >= '1' && k <= '4') selectOption(parseInt(k, 10) - 1);
      else if (e.key === 'ArrowLeft') setCurrent((c) => Math.max(1, c - 1));
      else if (e.key === 'ArrowRight') setCurrent((c) => Math.min(total, c + 1));
      else if (k === 'f') toggleFlag();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [locked, submitOpen, selectOption, total, toggleFlag]);

  useNetHandlers({
    onResponse: (payload, cmd) => {
      if (payload.startsWith('ERR|')) {
        const { code, message } = parseErr(payload);
        if (code === 'EXAM_ENDED' || code === 'ALREADY_SUBMITTED') {
          navigate('/result', { replace: true });
        } else {
          toast.error(message);
          setLocked(false);
        }
        return;
      }
      const parts = payload.split('|');
      if ((cmd === 'SUBMIT' || cmd === 'PRACTICE_SUBMIT') && parts[0] === 'OK' && parts.length >= 3) {
        const score = parseInt(parts[1], 10);
        const tot = parseInt(parts[2], 10);
        setResult({ score, total: tot, rank: '-', rid, mode });
        navigate('/result', { replace: true });
      }
    },
    onEvent: (payload) => {
      const parts = payload.split('|');
      if (parts.length < 3) return;
      const evtType = parts[1];
      const evtRid = parseInt(parts[2], 10);
      if (evtRid !== rid) return;

      if (evtType === 'RESULT' && parts.length >= 5) {
        const st = parts[3].split('/');
        const score = parseInt(st[0], 10) || 0;
        const tot = parseInt(st[1], 10) || total;
        setResult({ score, total: tot, rank: parts[4], rid, mode });
        navigate('/result', { replace: true });
      }
    },
  });

  if (!exam || !questions.length) return null;

  const q = questions[current - 1];
  const diff = q?.difficulty || 'medium';
  const unanswered = total - answeredCount;

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top bar */}
      <div className="sticky top-0 z-20 bg-white/85 dark:bg-slate-900/85 backdrop-blur-md border-b border-slate-200/70 dark:border-slate-800 px-4 sm:px-6 py-3">
        <div className="max-w-7xl mx-auto flex items-center gap-3 flex-wrap">
          <h1 className="font-extrabold text-slate-900 dark:text-white text-sm sm:text-base truncate">
            {mode === 'practice' ? 'LUYỆN TẬP CÁ NHÂN' : `BÀI THI: ${roomName || `Phòng #${rid}`}`}
          </h1>
          <div className="flex-1" />
          <Countdown seconds={exam.sec} onTimeUp={onTimeUp} />
          <Button variant="success" onClick={() => setSubmitOpen(true)} disabled={locked}>
            <Send size={15} /> Nộp bài
          </Button>
        </div>
        <div className="max-w-7xl mx-auto mt-3 h-1.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={answeredCount}>
          <div className="h-full rounded-full bg-emerald-500 transition-all duration-300" style={{ width: `${total ? (answeredCount / total) * 100 : 0}%` }} />
        </div>
      </div>

      <div className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 py-6 grid lg:grid-cols-[280px_1fr] gap-6">
        {/* Left: palette */}
        <Card className="card-pad h-fit lg:sticky lg:top-28 order-2 lg:order-1">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-bold text-slate-900 dark:text-white text-sm">Ma trận câu hỏi</h3>
            <Badge tone="brand">{answeredCount}/{total}</Badge>
          </div>
          <QuestionPalette
            count={total}
            current={current}
            answers={answers}
            flags={flags}
            onSelect={setCurrent}
          />
          <div className="flex items-center gap-4 mt-4 text-[11px] font-semibold text-slate-500 dark:text-slate-400">
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-emerald-500" /> Đã làm</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-600" /> Chưa làm</span>
            <span className="flex items-center gap-1.5"><Flag size={10} className="text-amber-500" /> Đánh dấu</span>
          </div>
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
          <p className="text-[11px] text-slate-400 dark:text-slate-500 mt-3 text-center">
            ← → chuyển câu · A–D / 1–4 chọn đáp án · F đánh dấu
          </p>
        </Card>

        {/* Right: question */}
        <Card className="card-pad order-1 lg:order-2">
          <div className="flex items-center gap-3 flex-wrap mb-5">
            <h2 className="text-lg font-extrabold text-slate-900 dark:text-white">
              Câu {current} <span className="text-slate-400 font-semibold">/ {total}</span>
            </h2>
            <Badge tone={DIFF_TONE[diff] || 'slate'}>{DIFF_LABELS[diff] || diff}</Badge>
            {flags.includes(current) && <Badge tone="amber"><Flag size={10} className="fill-amber-400" /> Xem lại</Badge>}
            <div className="flex-1" />
            <span className="text-sm text-slate-500 dark:text-slate-400 lg:hidden">Đã làm: <b className="text-brand-600 dark:text-brand-400">{answeredCount}/{total}</b></span>
          </div>

          <div className="bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 rounded-xl p-5 mb-5">
            <p className="text-[15px] font-semibold text-slate-800 dark:text-slate-100 leading-relaxed whitespace-pre-wrap">{q?.content}</p>
          </div>

          <div className="space-y-3">
            {OPT_LABELS.map((letter, i) => {
              const optKey = `opt_${'abcd'[i]}`;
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
                  <span
                    className={clsx(
                      'shrink-0 w-8 h-8 rounded-lg flex items-center justify-center text-sm font-extrabold border-2 transition-colors',
                      selected
                        ? 'border-brand-500 bg-brand-500 text-white'
                        : 'border-slate-300 dark:border-slate-600 text-slate-500 dark:text-slate-400'
                    )}
                  >
                    {letter}
                  </span>
                  <span className="pt-1 text-[15px] font-medium leading-relaxed">{q?.[optKey]}</span>
                  {selected && <CheckCircle2 size={18} className="ml-auto mt-1 text-brand-500 shrink-0" />}
                </button>
              );
            })}
          </div>

          {/* Nav */}
          <div className="flex items-center justify-between mt-6 pt-5 border-t border-slate-200 dark:border-slate-700">
            <Button variant="secondary" onClick={() => setCurrent((c) => Math.max(1, c - 1))} disabled={current <= 1}>
              <ChevronLeft size={16} /> Câu trước
            </Button>
            <span className="text-sm text-slate-500 dark:text-slate-400 hidden sm:block">
              Còn <b className={unanswered > 0 ? 'text-amber-600 dark:text-amber-400' : 'text-emerald-600 dark:text-emerald-400'}>{unanswered}</b> câu chưa làm
            </span>
            <Button variant="secondary" onClick={() => setCurrent((c) => Math.min(total, c + 1))} disabled={current >= total}>
              Câu sau <ChevronRight size={16} />
            </Button>
          </div>
        </Card>
      </div>

      {/* Submit confirm */}
      <Modal
        open={submitOpen}
        onClose={() => setSubmitOpen(false)}
        title="Xác nhận nộp bài"
        footer={
          <>
            <Button variant="secondary" onClick={() => setSubmitOpen(false)}>Hủy</Button>
            <Button variant="success" onClick={doSubmit}><Send size={15} /> Nộp bài ngay</Button>
          </>
        }
      >
        <div className="flex items-start gap-3">
          <AlertTriangle size={22} className="text-amber-500 shrink-0 mt-0.5" />
          <div className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
            {unanswered > 0 ? (
              <>Bạn còn <b className="text-amber-600 dark:text-amber-400">{unanswered} câu chưa trả lời</b>. Bạn có chắc chắn muốn nộp bài ngay bây giờ?</>
            ) : (
              <>Bạn đã làm đủ tất cả {total} câu. Bạn có chắc chắn muốn nộp bài?</>
            )}
            <p className="text-xs text-slate-400 mt-2">Sau khi nộp, bài thi không thể thay đổi.</p>
          </div>
        </div>
      </Modal>
    </div>
  );
}
