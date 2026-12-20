import { useEffect, useRef, useState, type FormEvent } from 'react';
import {
  Activity,
  ArrowLeft,
  Award,
  CheckSquare,
  Copy,
  Plus,
  Send,
  Square,
  StickyNote,
  Target,
  Trash2,
  Users,
  X,
} from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type {
  TeacherLeaderboardItem,
  TeacherStudentDetailResponse,
  TeacherStudentItem,
  TeacherStudentsResponse,
  TeacherWeeklyTrendResponse,
  UserMe,
} from '../types/api';

interface TeacherPanelViewProps {
  user: UserMe;
  onBack: () => void;
}

const STATUS_BADGE: Record<
  TeacherStudentItem['activity_status'],
  { label: string; bg: string; color: string }
> = {
  active: { label: 'Aktif', bg: 'var(--park-soft)', color: 'var(--park)' },
  inactive: { label: 'Pasif', bg: 'var(--brass-soft)', color: 'var(--brass)' },
  risk: { label: 'Riskli', bg: 'rgba(200, 29, 37, 0.12)', color: '#C81D25' },
};

export function TeacherPanelView({ user, onBack }: TeacherPanelViewProps) {
  const [teacherCode, setTeacherCode] = useState<string | null>(user.teacher_code);
  const [summary, setSummary] = useState<TeacherStudentsResponse['summary']>({
    total: 0,
    active: 0,
    inactive: 0,
    risk: 0,
  });
  const [students, setStudents] = useState<TeacherStudentItem[]>([]);
  const [allStudentsForSelect, setAllStudentsForSelect] = useState<TeacherStudentItem[]>([]);
  const [trend, setTrend] = useState<TeacherWeeklyTrendResponse | null>(null);
  const [leaderboard, setLeaderboard] = useState<TeacherLeaderboardItem[]>([]);

  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive' | 'risk'>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const didInitRef = useRef(false);

  // Öğrenci Detay Modalı
  const [detailLoading, setDetailLoading] = useState(false);
  const [detail, setDetail] = useState<TeacherStudentDetailResponse | null>(null);
  const [newNote, setNewNote] = useState('');
  const [newGoalTitle, setNewGoalTitle] = useState('');
  const [newGoalTarget, setNewGoalTarget] = useState('20');
  const [newGoalDeadline, setNewGoalDeadline] = useState('');

  // Mesaj formu
  const [recipientId, setRecipientId] = useState<string>('all');
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');
  const [sending, setSending] = useState(false);

  async function loadAll(initial = false) {
    if (initial) setLoading(true);
    setError(null);
    try {
      const [stuRes, trendRes, lbRes] = await Promise.all([
        api.teacher.students({ status: statusFilter, search: searchQuery }),
        api.teacher.weeklyTrend(),
        api.teacher.leaderboard(10),
      ]);
      setTeacherCode(stuRes.teacher_code ?? user.teacher_code);
      setSummary(stuRes.summary);
      setStudents(stuRes.students);
      if (statusFilter === 'all' && !searchQuery.trim()) {
        setAllStudentsForSelect(stuRes.students);
      }
      setTrend(trendRes);
      setLeaderboard(lbRes.leaderboard);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Öğretmen verileri yüklenemedi.');
    } finally {
      if (initial) setLoading(false);
    }
  }

  useEffect(() => {
    void loadAll(true);
  }, []);

  useEffect(() => {
    if (!didInitRef.current) {
      didInitRef.current = true;
      return;
    }
    void loadAll(false);
  }, [statusFilter]);

  useEffect(() => {
    if (!detail && !detailLoading) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') setDetail(null);
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [detail, detailLoading]);

  async function handleCopyCode() {
    if (!teacherCode) return;
    try {
      await navigator.clipboard.writeText(teacherCode);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }

  async function openStudentDetail(studentId: number) {
    setDetailLoading(true);
    setError(null);
    try {
      const res = await api.teacher.studentDetail(studentId);
      setDetail(res);
      setNewNote('');
      setNewGoalTitle('');
      setNewGoalTarget('20');
      setNewGoalDeadline('');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Öğrenci detayı alınamadı.');
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleAddNote(e: FormEvent) {
    e.preventDefault();
    if (!detail || !newNote.trim()) return;
    try {
      await api.teacher.createNote(detail.student.id, newNote.trim());
      setNewNote('');
      await openStudentDetail(detail.student.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Not eklenemedi.');
    }
  }

  async function handleDeleteNote(noteId: number) {
    if (!detail) return;
    try {
      await api.teacher.deleteNote(noteId);
      await openStudentDetail(detail.student.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Not silinemedi.');
    }
  }

  async function handleAddGoal(e: FormEvent) {
    e.preventDefault();
    if (!detail || !newGoalTitle.trim()) return;
    try {
      await api.teacher.createGoal({
        student_id: detail.student.id,
        title: newGoalTitle.trim(),
        target_words: Math.max(1, Number(newGoalTarget) || 20),
        deadline: newGoalDeadline.trim() || null,
      });
      setNewGoalTitle('');
      setNewGoalDeadline('');
      await openStudentDetail(detail.student.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Hedef eklenemedi.');
    }
  }

  async function handleToggleGoal(goalId: number) {
    if (!detail) return;
    try {
      await api.teacher.toggleGoal(goalId);
      await openStudentDetail(detail.student.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Hedef güncellenemedi.');
    }
  }

  async function handleDeleteGoal(goalId: number) {
    if (!detail) return;
    try {
      await api.teacher.deleteGoal(goalId);
      await openStudentDetail(detail.student.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Hedef silinemedi.');
    }
  }

  async function handleSendMessage(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (!subject.trim() || !body.trim()) {
      setError('Konu ve mesaj içeriği boş olamaz.');
      return;
    }

    setSending(true);
    try {
      const targetId = recipientId === 'all' ? null : Number(recipientId);
      const res = await api.teacher.sendMessage({
        recipient_id: targetId,
        subject: subject.trim(),
        body: body.trim(),
      });
      setNotice(`${res.sent_count} öğrenciye mesaj gönderildi.`);
      setSubject('');
      setBody('');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Mesaj gönderilemedi.');
    } finally {
      setSending(false);
    }
  }

  const maxTrendVal = trend ? Math.max(...trend.data, 1) : 1;

  return (
    <div className="min-h-screen flex flex-col max-w-[880px] mx-auto px-4 pb-10">
      <header className="py-4 flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)]">
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={onBack}
            className="btn-secondary p-2 cursor-pointer"
            aria-label="Haritaya Dön"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <p className="text-xs font-mono-num text-[var(--ink-muted)]">ÖĞRETMEN PANELİ</p>
            <h1 className="text-lg font-bold tracking-tight">Sınıf & Öğrenci Takibi</h1>
          </div>
        </div>

        {teacherCode && (
          <button
            type="button"
            onClick={() => void handleCopyCode()}
            className="px-3 py-1.5 rounded-lg border text-xs font-mono-num font-bold flex items-center gap-1.5 cursor-pointer"
            style={{
              borderColor: 'var(--brass)',
              background: 'var(--brass-soft)',
              color: 'var(--ink)',
            }}
          >
            <span>Kod: {teacherCode}</span>
            <Copy className="w-3.5 h-3.5" />
            {copied && <span className="text-[10px] text-[var(--park)]">Kopyalandı</span>}
          </button>
        )}
      </header>

      <div className="mt-5 space-y-5">
        {error && (
          <div className="px-3 py-2 rounded-md text-xs border border-[#C81D25]/40 bg-[#C81D25]/10 text-[#C81D25]">
            {error}
          </div>
        )}
        {notice && (
          <div
            className="px-3 py-2 rounded-md text-xs border"
            style={{ borderColor: 'var(--park)', background: 'var(--park-soft)', color: 'var(--park)' }}
          >
            {notice}
          </div>
        )}

        {/* Özet Kartları */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: 'Toplam Öğrenci', value: summary.total, color: 'var(--ink)' },
            { label: 'Aktif (<3 gün)', value: summary.active, color: 'var(--park)' },
            { label: 'Pasif (3–6 gün)', value: summary.inactive, color: 'var(--brass)' },
            { label: 'Riskli (7+ gün)', value: summary.risk, color: '#C81D25' },
          ].map((c) => (
            <div key={c.label} className="surface-card p-3.5">
              <p className="text-[11px] text-[var(--ink-muted)] font-medium">{c.label}</p>
              <p className="text-xl font-mono-num font-bold mt-1" style={{ color: c.color }}>
                {c.value}
              </p>
            </div>
          ))}
        </div>

        {/* Haftalık Aktivite Grafiği + Liderlik */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <section className="surface-card p-4 space-y-3">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-[var(--park)]" />
              <h2 className="text-sm font-bold">Son 7 Günlük Sınıf Aktivitesi</h2>
            </div>

            {trend ? (
              <div className="pt-2">
                <svg viewBox="0 0 350 130" className="w-full h-auto" aria-label="Haftalık aktivite grafiği">
                  <line x1="12" y1="98" x2="338" y2="98" stroke="var(--line-strong)" strokeWidth="1" />
                  {trend.data.map((val, idx) => {
                    const slotW = 46;
                    const x = 18 + idx * slotW;
                    const barH = Math.max(4, Math.round((val / maxTrendVal) * 72));
                    const y = 98 - barH;
                    const shortLabel = trend.labels[idx]?.split(' ')[1]?.replace(/[()]/g, '') ?? '';
                    return (
                      <g key={trend.labels[idx] || idx}>
                        <rect
                          x={x + 6}
                          y={y}
                          width="26"
                          height={barH}
                          rx="4"
                          fill={val > 0 ? '#1E6B52' : 'var(--bg-subtle)'}
                          stroke="var(--ink)"
                          strokeWidth="0.8"
                        />
                        <text
                          x={x + 19}
                          y={y - 5}
                          textAnchor="middle"
                          fontSize="10"
                          fontWeight="700"
                          fill="var(--ink)"
                        >
                          {val}
                        </text>
                        <text
                          x={x + 19}
                          y="114"
                          textAnchor="middle"
                          fontSize="9.5"
                          fill="var(--ink-muted)"
                        >
                          {shortLabel}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>
            ) : (
              <p className="text-xs text-[var(--ink-muted)]">Veri yükleniyor...</p>
            )}
          </section>

          <section className="surface-card p-4 space-y-3">
            <div className="flex items-center gap-2">
              <Award className="w-4 h-4 text-[var(--brass)]" />
              <h2 className="text-sm font-bold">Sınıf Sıralaması (Top 10)</h2>
            </div>

            {leaderboard.length === 0 ? (
              <p className="text-xs text-[var(--ink-muted)]">Henüz öğrenci kaydı yok.</p>
            ) : (
              <div className="space-y-1.5 max-h-[175px] overflow-y-auto pr-1">
                {leaderboard.map((item) => (
                  <div
                    key={item.id}
                    className="px-2.5 py-1.5 rounded border border-[var(--line)] bg-[var(--bg-paper)] flex items-center justify-between text-xs cursor-pointer hover:border-[var(--ink)]"
                    onClick={() => void openStudentDetail(item.id)}
                  >
                    <div className="flex items-center gap-2">
                      <span className="font-mono-num font-bold w-5 text-[var(--ink-muted)]">
                        #{item.rank}
                      </span>
                      <span className="font-semibold">{item.username}</span>
                    </div>
                    <span className="font-mono-num text-[var(--park)] font-semibold">
                      {item.words_learned} gör. · {item.mastered_words} kalıcı
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>

        {/* Öğrenci Listesi + Arama & Filtre */}
        <section className="surface-card p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Users className="w-4 h-4 text-[var(--park)]" />
              <h2 className="text-sm font-bold">Atanmış Öğrenciler ({students.length})</h2>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && void loadAll(false)}
                placeholder="Öğrenci ara..."
                className="px-2.5 py-1 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              />
              <select
                value={statusFilter}
                onChange={(e) =>
                  setStatusFilter(e.target.value as 'all' | 'active' | 'inactive' | 'risk')
                }
                className="px-2.5 py-1 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              >
                <option value="all">Tüm Durumlar</option>
                <option value="active">Aktif</option>
                <option value="inactive">Pasif</option>
                <option value="risk">Riskli</option>
              </select>
              <button
                type="button"
                onClick={() => void loadAll(false)}
                className="btn-secondary px-2.5 py-1 text-xs font-semibold cursor-pointer"
              >
                Ara
              </button>
            </div>
          </div>

          {loading ? (
            <p className="text-xs text-[var(--ink-muted)] py-4">Yükleniyor...</p>
          ) : students.length === 0 ? (
            <p className="text-xs text-[var(--ink-muted)] py-4">
              Kriterlere uyan atanmış öğrenci bulunamadı.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-[var(--line)] text-[var(--ink-muted)]">
                    <th className="py-2 pr-3 font-semibold">Öğrenci</th>
                    <th className="py-2 px-2 font-semibold">Durum</th>
                    <th className="py-2 px-2 font-semibold">Adım</th>
                    <th className="py-2 px-2 font-semibold">Görülen</th>
                    <th className="py-2 px-2 font-semibold">Kalıcı</th>
                    <th className="py-2 pl-2 text-right font-semibold">Detay</th>
                  </tr>
                </thead>
                <tbody>
                  {students.map((s) => {
                    const badge = STATUS_BADGE[s.activity_status];
                    return (
                      <tr key={s.id} className="border-b border-[var(--line)] last:border-none">
                        <td className="py-2.5 pr-3 font-semibold">{s.username}</td>
                        <td className="py-2.5 px-2">
                          <span
                            className="px-2 py-0.5 rounded text-[10px] font-mono-num font-bold"
                            style={{ background: badge.bg, color: badge.color }}
                          >
                            {badge.label} ({s.days_inactive}g)
                          </span>
                        </td>
                        <td className="py-2.5 px-2 font-mono-num">{s.current_step}</td>
                        <td className="py-2.5 px-2 font-mono-num">{s.words_learned}</td>
                        <td className="py-2.5 px-2 font-mono-num text-[var(--park)] font-semibold">
                          {s.mastered_words}
                        </td>
                        <td className="py-2.5 pl-2 text-right">
                          <button
                            type="button"
                            onClick={() => void openStudentDetail(s.id)}
                            className="btn-secondary px-2.5 py-1 text-[11px] font-semibold cursor-pointer"
                          >
                            İncele / Notlar
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* Öğrenciye Mesaj Gönder */}
        <section className="surface-card p-4 space-y-3">
          <div className="flex items-center gap-2">
            <Send className="w-4 h-4 text-[var(--accent)]" />
            <h2 className="text-sm font-bold">Öğrencilere Not / Ödev Mesajı Gönder</h2>
          </div>

          <form onSubmit={handleSendMessage} className="space-y-3">
            <div>
              <label className="block text-xs text-[var(--ink-muted)] mb-1">Alıcı</label>
              <select
                value={recipientId}
                onChange={(e) => setRecipientId(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              >
                <option value="all">Tüm Öğrencilerim ({allStudentsForSelect.length})</option>
                {allStudentsForSelect.map((s) => (
                  <option key={s.id} value={String(s.id)}>
                    {s.username}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs text-[var(--ink-muted)] mb-1">Konu</label>
              <input
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                placeholder="Örn: Haftalık Tekrar Hedefi"
                className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              />
            </div>

            <div>
              <label className="block text-xs text-[var(--ink-muted)] mb-1">Mesaj</label>
              <textarea
                rows={3}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder="Mesajınızı yazın..."
                className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              />
            </div>

            <button
              type="submit"
              disabled={sending || allStudentsForSelect.length === 0}
              className="btn-primary px-4 py-2 text-xs font-semibold cursor-pointer"
            >
              {sending ? 'Gönderiliyor...' : 'Mesajı Gönder'}
            </button>
          </form>
        </section>
      </div>

      {/* Öğrenci Detay Modalı */}
      {(detail || detailLoading) && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/55"
          onClick={() => setDetail(null)}
        >
          <div
            className="w-full max-w-[640px] surface-card p-5 space-y-4 max-h-[88vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            {detailLoading && !detail ? (
              <p className="text-sm text-[var(--ink-muted)] py-8 text-center">Yükleniyor...</p>
            ) : (
              detail && (
                <>
                  <div className="flex items-center justify-between border-b border-[var(--line)] pb-3">
                    <div>
                      <p className="text-[11px] font-mono-num text-[var(--ink-muted)]">
                        ÖĞRENCİ DETAYI
                      </p>
                      <h3 className="text-base font-bold">
                        {detail.student.username} · Adım {detail.student.current_step}
                      </h3>
                    </div>
                    <button
                      type="button"
                      onClick={() => setDetail(null)}
                      className="btn-secondary p-1.5 cursor-pointer"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>

                  {/* Tekrar Dağılımı */}
                  <div className="grid grid-cols-3 gap-2.5 text-center">
                    <div className="p-2.5 rounded-lg border border-[var(--line)] bg-[var(--bg-paper)]">
                      <div className="text-base font-mono-num font-bold">
                        {detail.student.repetition_breakdown.new_seen}
                      </div>
                      <div className="text-[11px] text-[var(--ink-muted)]">Yeni</div>
                    </div>
                    <div className="p-2.5 rounded-lg border border-[var(--line)] bg-[var(--bg-paper)]">
                      <div className="text-base font-mono-num font-bold">
                        {detail.student.repetition_breakdown.mid_level}
                      </div>
                      <div className="text-[11px] text-[var(--ink-muted)]">Gelişen</div>
                    </div>
                    <div className="p-2.5 rounded-lg border border-[var(--line)] bg-[var(--bg-paper)]">
                      <div className="text-base font-mono-num font-bold text-[var(--park)]">
                        {detail.student.repetition_breakdown.mastered}
                      </div>
                      <div className="text-[11px] text-[var(--ink-muted)]">Kalıcı</div>
                    </div>
                  </div>

                  {/* Son Çalışılan Kelimeler */}
                  <div className="space-y-2">
                    <h4 className="text-xs font-bold uppercase text-[var(--ink-muted)]">
                      Son Çalışılan Kelimeler
                    </h4>
                    {detail.recent_words.length === 0 ? (
                      <p className="text-xs text-[var(--ink-muted)]">Henüz kelime çalışılmamış.</p>
                    ) : (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                        {detail.recent_words.map((w) => (
                          <div
                            key={w.word_id}
                            className="px-2.5 py-1.5 rounded border border-[var(--line)] bg-[var(--bg-paper)] flex items-center justify-between text-xs"
                          >
                            <span className="truncate">
                              <strong>{w.english}</strong> — {w.turkish}
                            </span>
                            <span className="font-mono-num text-[10px] text-[var(--ink-muted)] shrink-0 ml-2">
                              {w.repetition_count}x · A.{w.next_review_step}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Öğretmen Notları */}
                  <div className="space-y-2 pt-2 border-t border-[var(--line)]">
                    <h4 className="text-xs font-bold uppercase text-[var(--ink-muted)] flex items-center gap-1.5">
                      <StickyNote className="w-3.5 h-3.5" /> Öğretmen Notları ({detail.notes.length})
                    </h4>
                    <form onSubmit={handleAddNote} className="flex gap-2">
                      <input
                        type="text"
                        value={newNote}
                        onChange={(e) => setNewNote(e.target.value)}
                        placeholder="Özel takip notu ekle..."
                        className="flex-1 px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                      />
                      <button
                        type="submit"
                        className="btn-primary px-3 py-1.5 text-xs font-semibold flex items-center gap-1 cursor-pointer"
                      >
                        <Plus className="w-3.5 h-3.5" /> Ekle
                      </button>
                    </form>
                    <div className="space-y-1.5">
                      {detail.notes.map((n) => (
                        <div
                          key={n.id}
                          className="px-2.5 py-2 rounded border border-[var(--line)] bg-[var(--bg-paper)] flex items-start justify-between gap-2 text-xs"
                        >
                          <p>{n.note}</p>
                          <button
                            type="button"
                            onClick={() => void handleDeleteNote(n.id)}
                            className="text-[#C81D25] p-0.5 cursor-pointer shrink-0"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Bireysel Hedefler */}
                  <div className="space-y-2 pt-2 border-t border-[var(--line)]">
                    <h4 className="text-xs font-bold uppercase text-[var(--ink-muted)] flex items-center gap-1.5">
                      <Target className="w-3.5 h-3.5" /> Bireysel Hedefler ({detail.goals.length})
                    </h4>
                    <form onSubmit={handleAddGoal} className="grid grid-cols-1 sm:grid-cols-5 gap-1.5">
                      <input
                        type="text"
                        value={newGoalTitle}
                        onChange={(e) => setNewGoalTitle(e.target.value)}
                        placeholder="Hedef başlığı..."
                        className="sm:col-span-2 px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                      />
                      <input
                        type="number"
                        min={1}
                        value={newGoalTarget}
                        onChange={(e) => setNewGoalTarget(e.target.value)}
                        placeholder="Kelime"
                        className="px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                      />
                      <input
                        type="date"
                        value={newGoalDeadline}
                        onChange={(e) => setNewGoalDeadline(e.target.value)}
                        aria-label="Hedef tarihi"
                        className="px-2 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                      />
                      <button
                        type="submit"
                        className="btn-primary px-3 py-1.5 text-xs font-semibold flex items-center justify-center gap-1 cursor-pointer"
                      >
                        <Plus className="w-3.5 h-3.5" /> Hedef Ekle
                      </button>
                    </form>
                    <div className="space-y-1.5">
                      {detail.goals.map((g) => (
                        <div
                          key={g.id}
                          className="px-2.5 py-2 rounded border border-[var(--line)] bg-[var(--bg-paper)] flex items-center justify-between gap-2 text-xs"
                        >
                          <button
                            type="button"
                            onClick={() => void handleToggleGoal(g.id)}
                            className="flex items-center gap-2 text-left cursor-pointer"
                          >
                            {g.is_completed ? (
                              <CheckSquare className="w-4 h-4 text-[var(--park)] shrink-0" />
                            ) : (
                              <Square className="w-4 h-4 text-[var(--ink-muted)] shrink-0" />
                            )}
                            <span className={g.is_completed ? 'line-through text-[var(--ink-muted)]' : 'font-medium'}>
                              {g.title} ({g.target_words} kelime{g.deadline ? ` · ${g.deadline}` : ''})
                            </span>
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleDeleteGoal(g.id)}
                            className="text-[#C81D25] p-0.5 cursor-pointer shrink-0"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                </>
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}
