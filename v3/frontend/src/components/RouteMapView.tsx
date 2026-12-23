import { useEffect, useRef, useState } from 'react';
import { GraduationCap, Mail, Search, Settings, Shield, Volume2, X } from 'lucide-react';
import { api } from '../lib/api';
import { playAudioUrl } from '../lib/audio';
import type {
  CourseStatsResponse,
  CourseSummary,
  TierWordItem,
  UnitStatusItem,
  UserMe,
  UserSettings,
  WordTierKey,
} from '../types/api';
import { InboxSheet } from './InboxSheet';
import { SettingsSheet } from './SettingsSheet';
import { UkRouteSvg } from './UkRouteSvg';

interface RouteMapViewProps {
  user: UserMe;
  userSettings: UserSettings;
  onUpdateSettings: (partial: Partial<UserSettings>) => void;
  onStartStudy: (courseId: number, unitId: number | null, mode: 'words' | 'sentences') => void;
  onOpenAdmin: () => void;
  onOpenTeacher: () => void;
  onLogout: () => void;
}

export function RouteMapView({
  user,
  userSettings,
  onUpdateSettings,
  onStartStudy,
  onOpenAdmin,
  onOpenTeacher,
  onLogout,
}: RouteMapViewProps) {
  const [courses, setCourses] = useState<CourseSummary[]>([]);
  const [activeCourseId, setActiveCourseId] = useState<number>(
    userSettings.active_course_id ?? user.active_course_id ?? 0,
  );
  const dashboardReqRef = useRef(0);
  const [units, setUnits] = useState<UnitStatusItem[]>([]);
  const [stats, setStats] = useState<CourseStatsResponse | null>(null);
  const [selectedUnitId, setSelectedUnitId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [resetNotice, setResetNotice] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [inboxOpen, setInboxOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [tierModalOpen, setTierModalOpen] = useState(false);
  const [activeTier, setActiveTier] = useState<WordTierKey>('new');
  const [tierWords, setTierWords] = useState<TierWordItem[]>([]);
  const [tierLoading, setTierLoading] = useState(false);
  const [tierError, setTierError] = useState<string | null>(null);
  const [tierSearch, setTierSearch] = useState('');

  useEffect(() => {
    if (!tierModalOpen) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        setTierModalOpen(false);
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [tierModalOpen]);

  async function openTierModal(tier: WordTierKey) {
    setActiveTier(tier);
    setTierSearch('');
    setTierError(null);
    setTierWords([]);
    setTierModalOpen(true);
    setTierLoading(true);
    try {
      const res = await api.courses.wordsByTier(activeCourseId, tier);
      setTierWords(res.words);
    } catch (err) {
      setTierError(err instanceof Error ? err.message : 'Kelimeler yüklenemedi.');
    } finally {
      setTierLoading(false);
    }
  }

  useEffect(() => {
    if (userSettings.active_course_id && userSettings.active_course_id !== activeCourseId) {
      setActiveCourseId(userSettings.active_course_id);
    }
  }, [userSettings.active_course_id]);

  async function loadDashboard(courseIdToLoad: number) {
    const reqId = ++dashboardReqRef.current;
    setLoading(true);
    setError(null);
    try {
      const coursesRes = await api.courses.list();
      if (reqId !== dashboardReqRef.current) return;
      setCourses(coursesRes.courses);

      let effectiveCourseId = courseIdToLoad;
      const matched = coursesRes.courses.find((c) => c.id === courseIdToLoad);
      if (coursesRes.courses.length > 0 && (!matched || matched.is_locked)) {
        const fallback = coursesRes.courses.find((c) => !c.is_locked) ?? coursesRes.courses[0];
        effectiveCourseId = fallback.id;
        setActiveCourseId(effectiveCourseId);
        onUpdateSettings({ active_course_id: effectiveCourseId });
        return;
      }
      if (!effectiveCourseId) {
        setUnits([]);
        setStats(null);
        return;
      }

      const [unitsRes, statsRes] = await Promise.all([
        api.courses.units(effectiveCourseId),
        api.courses.stats(effectiveCourseId),
      ]);
      if (reqId !== dashboardReqRef.current) return;

      setUnits(unitsRes.units);
      setStats(statsRes);

      if (unitsRes.units.length > 0) {
        // İlk henüz %100 görülmemiş açık durağı varsayılan seç
        const candidate =
          unitsRes.units.find((u) => !u.is_locked && u.progress.seen < u.progress.total) ??
          unitsRes.units[0];
        setSelectedUnitId(candidate.unit_id);
      }
    } catch (err) {
      if (reqId !== dashboardReqRef.current) return;
      setError(err instanceof Error ? err.message : 'Veriler yüklenemedi.');
    } finally {
      if (reqId === dashboardReqRef.current) {
        setLoading(false);
      }
    }
  }

  useEffect(() => {
    loadDashboard(activeCourseId);
  }, [activeCourseId]);

  useEffect(() => {
    const refreshInbox = () => {
      if (document.hidden) return;
      api.messages
        .inbox()
        .then((res) => setUnreadCount(res.unread_count))
        .catch(() => {});
    };
    const onVisibilityChange = () => {
      if (!document.hidden) refreshInbox();
    };
    refreshInbox();
    const timer = window.setInterval(refreshInbox, 45000);
    document.addEventListener('visibilitychange', onVisibilityChange);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', onVisibilityChange);
    };
  }, []);

  const activeCourse: CourseSummary = courses.find((c) => c.id === activeCourseId) ??
    courses[0] ?? {
      id: activeCourseId,
      name: 'DEPS Pre-A1',
      slug: 'deps-pre-a1',
      level: 'Pre-A1',
      description: null,
      order_number: 1,
      lock_units: true,
      unit_count: 6,
      total_words: stats?.total_words ?? 300,
      permanent_percentage: 0,
    };

  const nextLockedIdx = courses.findIndex((c) => c.is_locked);
  const nextLockedCourse = nextLockedIdx >= 0 ? courses[nextLockedIdx] : undefined;
  const prerequisiteCourse = nextLockedIdx > 0 ? courses[nextLockedIdx - 1] : activeCourse;
  const selectedUnit = units.find((u) => u.unit_id === selectedUnitId) ?? units[0] ?? null;

  return (
    <div className="max-w-[460px] mx-auto px-4 pb-[calc(2rem+env(safe-area-inset-bottom))]">
      {/* Başlık */}
      <header className="py-3.5 flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)]">
        <div className="flex items-center gap-2 min-w-[170px] flex-1">
          <svg width="32" height="32" viewBox="0 0 36 36" fill="none" aria-hidden="true" className="shrink-0">
            <circle cx="18" cy="18" r="13" stroke="#C81D25" strokeWidth="5" />
            <rect x="2" y="14.5" width="32" height="7" rx="1.5" fill="var(--ink)" />
            <text x="18" y="19.5" textAnchor="middle" fill="#F5F1E8" fontSize="12" fontWeight="700" fontFamily="SF Mono, monospace">
              EB
            </text>
          </svg>
          <div className="min-w-0">
            <div className="text-sm font-bold tracking-tight leading-tight flex items-center gap-1.5 whitespace-nowrap">
              <span>{userSettings.avatar || '🚌'}</span>
              <span>EnglishBus</span>
            </div>
            <div className="text-xs font-mono-num text-[var(--ink-muted)] truncate">
              {activeCourse.name} · Adım {stats?.current_step ?? 1}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1 sm:gap-1.5 shrink-0 ml-auto">
          {user.role === 'admin' && (
            <button
              type="button"
              onClick={onOpenAdmin}
              className="btn-secondary p-1.5 sm:p-2 min-h-[36px] min-w-[36px] flex items-center justify-center cursor-pointer"
              aria-label="Yönetim Paneli"
              title="Yönetim Paneli"
            >
              <Shield className="w-4 h-4 text-[var(--accent)]" />
            </button>
          )}
          {(user.role === 'teacher' || user.role === 'admin') && (
            <button
              type="button"
              onClick={onOpenTeacher}
              className="btn-secondary p-1.5 sm:p-2 min-h-[36px] min-w-[36px] flex items-center justify-center cursor-pointer"
              aria-label="Öğretmen Paneli"
              title="Öğretmen Paneli"
            >
              <GraduationCap className="w-4 h-4 text-[var(--park)]" />
            </button>
          )}
          <button
            type="button"
            onClick={() => setInboxOpen(true)}
            className="btn-secondary p-1.5 sm:p-2 min-h-[36px] min-w-[36px] flex items-center justify-center cursor-pointer relative"
            aria-label="Gelen Kutusu"
            title="Gelen Kutusu"
          >
            <Mail className="w-4 h-4" />
            {unreadCount > 0 && (
              <span
                className="absolute -top-1 -right-1 min-w-[16px] h-4 px-1 rounded-full text-[10px] font-mono-num font-bold text-white flex items-center justify-center"
                style={{ background: '#C81D25' }}
              >
                {unreadCount}
              </span>
            )}
          </button>
          <button
            type="button"
            onClick={() => setSettingsOpen(true)}
            className="btn-secondary p-1.5 sm:p-2 min-h-[36px] min-w-[36px] flex items-center justify-center cursor-pointer"
            aria-label="Ayarlar"
          >
            <Settings className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => onStartStudy(activeCourseId, null, 'words')}
            className="btn-primary px-2.5 sm:px-3 py-1.5 sm:py-2 text-xs font-semibold cursor-pointer whitespace-nowrap"
          >
            Devam Et →
          </button>
        </div>
      </header>

      {resetNotice && (
        <div
          className="mt-3 px-3 py-2 rounded-lg text-xs font-medium border flex items-center justify-between gap-2"
          style={{
            borderColor: 'var(--park)',
            background: 'var(--park-soft)',
            color: 'var(--park)',
          }}
        >
          <span>{resetNotice}</span>
          <button
            type="button"
            onClick={() => setResetNotice(null)}
            className="underline text-[11px] cursor-pointer"
          >
            Tamam
          </button>
        </div>
      )}

      {courses.length > 1 && (
        <div className="pt-3 space-y-1.5">
          <select
            value={activeCourseId}
            onChange={(e) => {
              const nextId = Number(e.target.value);
              const target = courses.find((c) => c.id === nextId);
              if (target?.is_locked) return;
              setActiveCourseId(nextId);
              onUpdateSettings({ active_course_id: nextId });
            }}
            className="w-full px-3 py-2 text-xs font-medium rounded-lg border border-[var(--line-strong)] bg-[var(--bg-surface)]"
          >
            {courses.map((c) => (
              <option key={c.id} value={c.id} disabled={Boolean(c.is_locked)}>
                {c.is_locked
                  ? `🔒 ${c.name} (${c.total_words} kelime · Kilitli)`
                  : `${c.name} (${c.total_words} kelime${c.is_completed ? ' · ✓' : ''})`}
              </option>
            ))}
          </select>
          {user.role !== 'admin' && nextLockedCourse && (
            <p className="text-[11px] text-[var(--ink-muted)] px-0.5 leading-snug">
              🔒 {nextLockedCourse.name} için {prerequisiteCourse.name} kursunda %100 Kalıcı
              gerekli (şu an %{Math.round(prerequisiteCourse.permanent_percentage ?? 0)})
            </p>
          )}
        </div>
      )}

      {loading ? (
        <div className="py-16 text-center text-sm text-[var(--ink-muted)]">Güzergâh yükleniyor...</div>
      ) : error ? (
        <div className="mt-6 surface-card p-5 text-center space-y-3">
          <p className="text-sm text-[#C81D25]">{error}</p>
          <button type="button" onClick={() => loadDashboard(activeCourseId)} className="btn-primary px-4 py-2 text-xs font-semibold cursor-pointer">
            Tekrar Dene
          </button>
        </div>
      ) : (
        <div className="pt-4 space-y-4">
          {/* 3'lü Kompakt Tekrar Özeti (Tıklanabilir) */}
          <div className="grid grid-cols-3 gap-2.5">
            <button
              type="button"
              onClick={() => void openTierModal('new')}
              className="surface-card px-3 py-2.5 text-center cursor-pointer transition-colors hover:border-[var(--ink)]"
              title="Yeni kelimeleri listele"
            >
              <div className="text-lg font-bold font-mono-num leading-tight">{stats?.new_seen ?? 0}</div>
              <div className="text-xs text-[var(--ink-muted)] mt-0.5">Yeni</div>
            </button>
            <button
              type="button"
              onClick={() => void openTierModal('mid')}
              className="surface-card px-3 py-2.5 text-center cursor-pointer transition-colors hover:border-[var(--ink)]"
              title="Gelişen kelimeleri listele"
            >
              <div className="text-lg font-bold font-mono-num leading-tight">{stats?.mid_level ?? 0}</div>
              <div className="text-xs text-[var(--ink-muted)] mt-0.5">Gelişen</div>
            </button>
            <button
              type="button"
              onClick={() => void openTierModal('mastered')}
              className="surface-card px-3 py-2.5 text-center cursor-pointer transition-colors hover:border-[var(--park)]"
              title="Kalıcı kelimeleri listele"
            >
              <div className="text-lg font-bold font-mono-num leading-tight" style={{ color: 'var(--park)' }}>
                {stats?.mastered ?? 0}
              </div>
              <div className="text-xs text-[var(--ink-muted)] mt-0.5">Kalıcı</div>
            </button>
          </div>

          {/* Seçili Durak Bileti */}
          {selectedUnit && (
            <div className="surface-card p-4 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span
                      className="text-xs font-mono-num font-bold px-2 py-0.5 rounded"
                      style={{ background: 'var(--brass-soft)', color: 'var(--brass)' }}
                    >
                      {selectedUnit.stop_label.toUpperCase()}
                    </span>
                    <span className="text-xs font-mono-num text-[var(--ink-muted)]">
                      {selectedUnit.is_locked
                        ? 'KİLİTLİ'
                        : selectedUnit.progress.total > 0 && selectedUnit.progress.seen >= selectedUnit.progress.total
                          ? 'GEÇİLDİ'
                          : 'DURAK HAZIR'}
                    </span>
                  </div>
                  <h1 className="text-lg font-bold mt-1.5 leading-snug">{selectedUnit.name}</h1>
                </div>
                <span className="text-xs font-mono-num font-semibold px-2 py-1 rounded bg-[var(--bg-subtle)] shrink-0">
                  {selectedUnit.progress.seen} / {selectedUnit.progress.total}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-2.5 pt-1">
                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-[var(--ink-muted)]">Görülen</span>
                    <span className="font-mono-num font-semibold">%{Math.round(selectedUnit.progress.seen_percentage)}</span>
                  </div>
                  <div className="h-1.5 w-full rounded bg-[var(--bg-subtle)] overflow-hidden">
                    <div
                      className="h-full rounded transition-all duration-300"
                      style={{ width: `${selectedUnit.progress.seen_percentage}%`, background: 'var(--accent)' }}
                    />
                  </div>
                </div>
                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-[var(--ink-muted)]">Gelişen+</span>
                    <span className="font-mono-num font-semibold">%{Math.round(selectedUnit.progress.mastered_percentage)}</span>
                  </div>
                  <div className="h-1.5 w-full rounded bg-[var(--bg-subtle)] overflow-hidden">
                    <div
                      className="h-full rounded transition-all duration-300"
                      style={{ width: `${selectedUnit.progress.mastered_percentage}%`, background: 'var(--brass)' }}
                    />
                  </div>
                </div>
                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-[var(--ink-muted)]">Kalıcı</span>
                    <span className="font-mono-num font-semibold">%{Math.round(selectedUnit.progress.permanent_percentage)}</span>
                  </div>
                  <div className="h-1.5 w-full rounded bg-[var(--bg-subtle)] overflow-hidden">
                    <div
                      className="h-full rounded transition-all duration-300"
                      style={{ width: `${selectedUnit.progress.permanent_percentage}%`, background: 'var(--park)' }}
                    />
                  </div>
                </div>
              </div>

              {selectedUnit.is_locked && selectedUnit.lock_reason && (
                <div className="px-3 py-2 rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)] text-[11px] text-[var(--ink-muted)] leading-snug">
                  🔒 {selectedUnit.lock_reason}
                </div>
              )}

              <div className="ticket-divider pt-3 grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  disabled={selectedUnit.is_locked}
                  onClick={() => onStartStudy(activeCourseId, selectedUnit.unit_id, 'words')}
                  className="btn-primary py-2 px-3 text-xs font-semibold cursor-pointer"
                >
                  {selectedUnit.is_locked ? 'Durak Kilitli' : 'Bu Durakta Çalış →'}
                </button>
                <button
                  type="button"
                  onClick={() => onStartStudy(activeCourseId, null, 'sentences')}
                  className="btn-secondary py-2 px-3 text-xs font-medium cursor-pointer"
                >
                  Cümle Pratiği
                </button>
              </div>
            </div>
          )}

          {/* Dikey 2D İngiltere Güzergâh Haritası */}
          <div className="surface-card p-3 overflow-hidden">
            <div className="flex items-center justify-between px-1 pb-2.5 mb-2 border-b border-[var(--line)]">
              <span className="text-xs font-mono-num text-[var(--ink-muted)]">
                İNGİLTERE HATTI · {units.length} DURAK
              </span>
              <span className="text-xs font-mono-num text-[var(--ink-muted)]">
                Bugün: {stats?.daily_new_count ?? 0}
                {userSettings.daily_goal > 0 ? ` / ${userSettings.daily_goal}` : ''} yeni
              </span>
            </div>

            <UkRouteSvg
              units={units}
              selectedUnitId={selectedUnitId}
              onSelectUnit={(id) => setSelectedUnitId(id)}
            />
          </div>
        </div>
      )}

      <SettingsSheet
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        username={user.username}
        courses={courses}
        activeCourseId={activeCourseId}
        settings={userSettings}
        onUpdateSettings={onUpdateSettings}
        onResetSuccess={(resetCourseId, resetCourseName) => {
          setResetNotice(`"${resetCourseName}" kursundaki ilerlemeniz başarıyla sıfırlandı.`);
          if (resetCourseId === activeCourseId) {
            void loadDashboard(activeCourseId);
          }
        }}
        onLogout={onLogout}
      />

      {inboxOpen && (
        <InboxSheet
          onClose={() => setInboxOpen(false)}
          onUnreadChange={(cnt) => setUnreadCount(cnt)}
        />
      )}

      {tierModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/55"
          onClick={() => setTierModalOpen(false)}
        >
          <div
            className="w-full max-w-[440px] surface-card p-4 space-y-3 max-h-[82vh] flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[var(--line)] pb-2.5 shrink-0">
              <div>
                <p className="text-[11px] font-mono-num text-[var(--ink-muted)] uppercase">
                  {activeCourse.name}
                </p>
                <h2 className="text-base font-bold leading-snug">
                  {activeTier === 'new'
                    ? 'Yeni Kelimeler'
                    : activeTier === 'mid'
                      ? 'Gelişen Kelimeler'
                      : 'Kalıcı Kelimeler'}{' '}
                  <span className="text-xs font-mono-num text-[var(--ink-muted)]">
                    ({tierWords.length})
                  </span>
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setTierModalOpen(false)}
                className="btn-secondary p-1.5 cursor-pointer"
                aria-label="Kapat"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {!tierLoading && !tierError && tierWords.length > 8 && (
              <div className="relative shrink-0">
                <Search className="w-3.5 h-3.5 text-[var(--ink-muted)] absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={tierSearch}
                  onChange={(e) => setTierSearch(e.target.value)}
                  placeholder="Kelime ara (İngilizce veya Türkçe)..."
                  className="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                />
              </div>
            )}

            <div className="overflow-y-auto space-y-1.5 min-h-[120px] pr-0.5">
              {tierLoading ? (
                <p className="text-xs text-[var(--ink-muted)] py-8 text-center">
                  Kelimeler yükleniyor...
                </p>
              ) : tierError ? (
                <p className="text-xs text-[#C81D25] py-6 text-center">{tierError}</p>
              ) : tierWords.length === 0 ? (
                <p className="text-xs text-[var(--ink-muted)] py-8 text-center">
                  Bu kategoride henüz kelime yok.
                </p>
              ) : (
                tierWords
                  .filter((w) => {
                    const q = tierSearch.trim().toLowerCase();
                    if (!q) return true;
                    return (
                      w.english.toLowerCase().includes(q) ||
                      w.turkish.toLowerCase().includes(q)
                    );
                  })
                  .map((w) => (
                    <div
                      key={w.word_id}
                      className="flex items-center justify-between gap-2 px-3 py-2 rounded-lg border border-[var(--line)] bg-[var(--bg-paper)]"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2">
                          <span className="text-[11px] font-mono-num text-[var(--ink-muted)]">
                            #{w.order_number}
                          </span>
                          <span className="text-sm font-bold truncate">{w.english}</span>
                          <span className="text-[10px] font-mono-num px-1.5 py-0.5 rounded bg-[var(--bg-subtle)] text-[var(--ink-muted)] shrink-0">
                            {w.stop_label}
                          </span>
                        </div>
                        <p className="text-xs text-[var(--ink-muted)] truncate mt-0.5">
                          {w.turkish}
                        </p>
                      </div>

                      <div className="flex items-center gap-1.5 shrink-0">
                        <span
                          className="text-[11px] font-mono-num font-semibold px-1.5 py-0.5 rounded"
                          style={{
                            background:
                              activeTier === 'mastered'
                                ? 'var(--park-soft)'
                                : 'var(--brass-soft)',
                            color:
                              activeTier === 'mastered'
                                ? 'var(--park)'
                                : 'var(--brass)',
                          }}
                          title={`Tekrar: ${w.repetition_count} · Sonraki adım: ${w.next_review_step}`}
                        >
                          {w.repetition_count}×
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            playAudioUrl(
                              w.audio_en_url,
                              w.english,
                              'en-US',
                              userSettings.audio_speed ?? 1.0,
                            )
                          }
                          className="btn-secondary p-1.5 cursor-pointer"
                          aria-label={`${w.english} seslendir`}
                          title="Telaffuzu dinle"
                        >
                          <Volume2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
