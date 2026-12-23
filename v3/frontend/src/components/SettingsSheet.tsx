import { useEffect, useState, type FormEvent } from 'react';
import { AlertTriangle, ChevronDown, Moon, Sun, Volume2, X } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { CourseSummary, UserSettings } from '../types/api';

export type ThemeMode = 'paper' | 'night';

export interface AccentOption {
  id: UserSettings['accent_id'];
  label: string;
  hex: string;
  hoverHex: string;
}

export const ACCENT_OPTIONS: AccentOption[] = [
  { id: 'routemaster', label: 'Routemaster Kırmızısı', hex: '#C81D25', hoverHex: '#A6151C' },
  { id: 'park', label: 'İngiliz Park Yeşili', hex: '#1B6B52', hoverHex: '#13523E' },
  { id: 'navy', label: 'Londra Laciverti', hex: '#1D4E89', hoverHex: '#153B68' },
];

export const AVATAR_OPTIONS = [
  '🚌', '👦', '👧', '👨', '👩', '👱', '👱‍♀️', '👴', '👵', '🦁',
  '🐯', '🐼', '🐨', '🐸', '🐙', '🦄', '🤖', '🦉', '🧭', '🇬🇧',
];

interface SettingsSheetProps {
  open: boolean;
  onClose: () => void;
  username: string;
  courses: CourseSummary[];
  activeCourseId: number;
  settings: UserSettings;
  onUpdateSettings: (partial: Partial<UserSettings>) => void;
  onResetSuccess: (resetCourseId: number, resetCourseName: string) => void;
  onLogout: () => void;
}

export function SettingsSheet({
  open,
  onClose,
  username,
  courses,
  activeCourseId,
  settings,
  onUpdateSettings,
  onResetSuccess,
  onLogout,
}: SettingsSheetProps) {
  const [avatarPickerOpen, setAvatarPickerOpen] = useState(false);
  const [dangerOpen, setDangerOpen] = useState(false);
  const [selectedResetCourseId, setSelectedResetCourseId] = useState<string>('');
  const [resetModalOpen, setResetModalOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [resetLoading, setResetLoading] = useState(false);
  const [resetError, setResetError] = useState<string | null>(null);
  const [logoutConfirmOpen, setLogoutConfirmOpen] = useState(false);

  useEffect(() => {
    if (!open) {
      setAvatarPickerOpen(false);
      setDangerOpen(false);
      setSelectedResetCourseId('');
      setResetModalOpen(false);
      setPassword('');
      setResetError(null);
      setLogoutConfirmOpen(false);
    } else {
      setSelectedResetCourseId(String(activeCourseId || ''));
    }
  }, [open, activeCourseId]);

  useEffect(() => {
    if (!open) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (resetModalOpen) {
          setResetModalOpen(false);
          setPassword('');
          setResetError(null);
        } else if (logoutConfirmOpen) {
          setLogoutConfirmOpen(false);
        } else {
          onClose();
        }
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, resetModalOpen, logoutConfirmOpen, onClose]);

  if (!open) return null;

  const targetCourse = courses.find((c) => c.id === Number(selectedResetCourseId));
  const targetCourseName = targetCourse?.name ?? 'Seçili Kurs';

  async function handleReset(e: FormEvent) {
    e.preventDefault();
    setResetError(null);
    const targetId = Number(selectedResetCourseId);
    if (!targetId) {
      setResetError('Lütfen sıfırlanacak bir kurs seçin.');
      return;
    }
    if (!password) {
      setResetError('Onay için şifrenizi girin.');
      return;
    }

    setResetLoading(true);
    try {
      await api.study.reset(targetId, password);
      setPassword('');
      setResetModalOpen(false);
      onResetSuccess(targetId, targetCourseName);
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        setResetError(err.message);
      } else {
        setResetError('Sıfırlama sırasında hata oluştu.');
      }
    } finally {
      setResetLoading(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4 bg-black/50"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Ayarlar"
    >
      <div
        className="w-full max-w-[440px] surface-card p-5 pb-[calc(1.25rem+env(safe-area-inset-bottom))] rounded-t-2xl sm:rounded-2xl space-y-4 max-h-[90dvh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Başlık & Avatar */}
        <div className="flex items-center justify-between pb-3 border-b border-[var(--line)]">
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => setAvatarPickerOpen((p) => !p)}
              className="w-10 h-10 rounded-xl border border-[var(--line-strong)] bg-[var(--bg-paper)] text-xl flex items-center justify-center cursor-pointer hover:opacity-90"
              title="Avatar Seç"
            >
              {settings.avatar || '🚌'}
            </button>
            <div>
              <h2 className="text-base font-bold">Ayarlar</h2>
              <p className="text-xs font-mono-num text-[var(--ink-muted)]">
                @{username} ·{' '}
                <button
                  type="button"
                  onClick={() => setAvatarPickerOpen((p) => !p)}
                  className="underline cursor-pointer"
                >
                  Avatarı Değiştir
                </button>
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="btn-secondary p-1.5 cursor-pointer"
            aria-label="Kapat"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* 20 Emoji Avatar Seçici */}
        {avatarPickerOpen && (
          <div className="p-3 rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)] space-y-2">
            <span className="text-[11px] font-mono-num uppercase text-[var(--ink-muted)]">
              Avatar Seç (20 Seçenek)
            </span>
            <div className="grid grid-cols-10 gap-1">
              {AVATAR_OPTIONS.map((emoji) => {
                const active = settings.avatar === emoji;
                return (
                  <button
                    key={emoji}
                    type="button"
                    onClick={() => {
                      onUpdateSettings({ avatar: emoji });
                      setAvatarPickerOpen(false);
                    }}
                    className="h-8 rounded text-base flex items-center justify-center cursor-pointer border"
                    style={
                      active
                        ? { borderColor: 'var(--accent)', background: 'var(--bg-surface)' }
                        : { borderColor: 'transparent' }
                    }
                  >
                    {emoji}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Görünüm Teması */}
        <div className="space-y-2">
          <span className="text-xs font-mono-num uppercase text-[var(--ink-muted)]">Harita Teması</span>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => onUpdateSettings({ theme: 'paper' })}
              className="py-2 px-3 text-xs font-semibold rounded-lg border cursor-pointer flex items-center justify-center gap-1.5"
              style={
                settings.theme === 'paper'
                  ? { backgroundColor: 'var(--ink)', color: 'var(--bg-paper)', borderColor: 'var(--ink)' }
                  : { borderColor: 'var(--line-strong)', color: 'var(--ink)' }
              }
            >
              <Sun className="w-3.5 h-3.5" /> Harita Kâğıdı
            </button>
            <button
              type="button"
              onClick={() => onUpdateSettings({ theme: 'night' })}
              className="py-2 px-3 text-xs font-semibold rounded-lg border cursor-pointer flex items-center justify-center gap-1.5"
              style={
                settings.theme === 'night'
                  ? { backgroundColor: 'var(--ink)', color: 'var(--bg-paper)', borderColor: 'var(--ink)' }
                  : { borderColor: 'var(--line-strong)', color: 'var(--ink)' }
              }
            >
              <Moon className="w-3.5 h-3.5" /> Londra Akşamı
            </button>
          </div>
        </div>

        {/* Vurgu Rengi */}
        <div className="space-y-2">
          <span className="text-xs font-mono-num uppercase text-[var(--ink-muted)]">Vurgu Rengi</span>
          <div className="grid grid-cols-3 gap-2">
            {ACCENT_OPTIONS.map((opt) => {
              const selected = opt.id === settings.accent_id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => onUpdateSettings({ accent_id: opt.id })}
                  className="p-2 rounded-lg border text-xs font-medium cursor-pointer flex items-center gap-2"
                  style={{
                    borderColor: selected ? opt.hex : 'var(--line-strong)',
                    backgroundColor: selected ? 'var(--bg-paper)' : 'transparent',
                  }}
                >
                  <span className="w-3.5 h-3.5 rounded-sm shrink-0" style={{ backgroundColor: opt.hex }} />
                  <span className="truncate">{opt.label.split(' ')[0]}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Çalışma ve Ses Ayarları */}
        <div className="pt-3 border-t border-[var(--line)] space-y-3">
          <span className="text-xs font-mono-num uppercase text-[var(--ink-muted)] flex items-center gap-1.5">
            <Volume2 className="w-3.5 h-3.5" /> Çalışma & Ses Ayarları
          </span>

          <label className="flex items-center justify-between gap-3 cursor-pointer">
            <div>
              <p className="text-xs font-semibold">Otomatik Telaffuz</p>
              <p className="text-[11px] text-[var(--ink-muted)]">Kart açılınca ve gösterilince sesi otomatik çal</p>
            </div>
            <input
              type="checkbox"
              checked={settings.auto_play}
              onChange={(e) => onUpdateSettings({ auto_play: e.target.checked })}
            />
          </label>

          <label className="flex items-center justify-between gap-3 cursor-pointer">
            <div>
              <p className="text-xs font-semibold">Görsel Destek</p>
              <p className="text-[11px] text-[var(--ink-muted)]">Kapalıyken sadece kelime görünür (kendini test et)</p>
            </div>
            <input
              type="checkbox"
              checked={settings.show_images}
              onChange={(e) => onUpdateSettings({ show_images: e.target.checked })}
            />
          </label>

          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="font-semibold">Kelime Ses Hızı</span>
              <span className="font-mono-num text-[var(--ink-muted)]">
                {settings.audio_speed.toFixed(2)}x
              </span>
            </div>
            <input
              type="range"
              min="0.75"
              max="1.25"
              step="0.05"
              value={settings.audio_speed}
              onChange={(e) => onUpdateSettings({ audio_speed: Number(e.target.value) })}
              className="w-full accent-[var(--accent)] cursor-pointer"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="font-semibold">Cümle Ses Hızı</span>
              <span className="font-mono-num text-[var(--ink-muted)]">
                {(settings.sentence_audio_speed ?? 1.0).toFixed(2)}x
              </span>
            </div>
            <input
              type="range"
              min="0.75"
              max="1.25"
              step="0.05"
              value={settings.sentence_audio_speed ?? 1.0}
              onChange={(e) => onUpdateSettings({ sentence_audio_speed: Number(e.target.value) })}
              className="w-full accent-[var(--park)] cursor-pointer"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="font-semibold">Günlük Yeni Kelime Hedefi</span>
              <span className="font-mono-num text-[var(--ink-muted)]">
                {settings.daily_goal === 0 ? 'Hedef Yok' : `${settings.daily_goal} Kelime`}
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="50"
              step="5"
              value={settings.daily_goal}
              onChange={(e) => onUpdateSettings({ daily_goal: Number(e.target.value) })}
              className="w-full accent-[var(--park)] cursor-pointer"
            />
          </div>
        </div>

        {/* Gelişmiş & Güvenlik Accordion (Kurs Sıfırlama) */}
        <div className="pt-3 border-t border-[var(--line)] space-y-2.5">
          <button
            type="button"
            onClick={() => setDangerOpen((p) => !p)}
            className="w-full flex items-center justify-between text-xs font-bold text-[#C81D25] py-1 cursor-pointer"
          >
            <span className="flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5" /> Gelişmiş & Güvenlik (Kursu Sıfırla)
            </span>
            <ChevronDown
              className={`w-4 h-4 transition-transform ${dangerOpen ? 'rotate-180' : ''}`}
            />
          </button>

          {dangerOpen && (
            <div className="p-3 rounded-lg border border-[#C81D25]/40 bg-[#C81D25]/5 space-y-2.5">
              <p className="text-[11px] text-[#C81D25] leading-relaxed font-medium">
                ⚠️ Dikkat! Bu işlem geri alınamaz. Seçtiğiniz kursun tüm adım ve tekrar geçmişi
                kalıcı olarak silinecektir.
              </p>

              <select
                value={selectedResetCourseId}
                onChange={(e) => setSelectedResetCourseId(e.target.value)}
                className="w-full px-2.5 py-2 text-xs rounded-md border border-[var(--line-strong)] bg-[var(--bg-surface)]"
              >
                <option value="">-- Sıfırlanacak Kursu Seçin --</option>
                {courses.map((c) => (
                  <option key={c.id} value={String(c.id)}>
                    {c.name} ({c.total_words} kelime)
                  </option>
                ))}
              </select>

              <button
                type="button"
                disabled={!selectedResetCourseId}
                onClick={() => {
                  setResetError(null);
                  setPassword('');
                  setResetModalOpen(true);
                }}
                className="w-full py-2 px-3 text-xs font-bold rounded-md bg-[#C81D25] text-white disabled:opacity-40 cursor-pointer"
              >
                SEÇİLİ KURSU SIFIRLA
              </button>
            </div>
          )}

          {/* Çıkış Yap + Onay */}
          {!logoutConfirmOpen ? (
            <button
              type="button"
              onClick={() => setLogoutConfirmOpen(true)}
              className="btn-secondary w-full py-2 text-xs font-medium cursor-pointer"
            >
              Çıkış Yap
            </button>
          ) : (
            <div className="p-3 rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)] space-y-2">
              <p className="text-xs font-medium">
                Hesabınızdan çıkış yapmak istediğinize emin misiniz?
              </p>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setLogoutConfirmOpen(false)}
                  className="btn-secondary py-1.5 text-xs font-medium cursor-pointer"
                >
                  Vazgeç
                </button>
                <button
                  type="button"
                  onClick={onLogout}
                  className="py-1.5 text-xs font-semibold rounded-md bg-[#C81D25] text-white cursor-pointer"
                >
                  Çıkış Yap
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Şifre Onaylı Ayrı Kurs Sıfırlama Uyarı Modalı */}
      {resetModalOpen && (
        <div
          className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/65"
          onClick={(e) => {
            e.stopPropagation();
            setResetModalOpen(false);
          }}
        >
          <form
            onSubmit={handleReset}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-[360px] surface-card p-5 space-y-3 border-2 border-[#C81D25]"
          >
            <div className="flex items-center gap-2 text-[#C81D25]">
              <AlertTriangle className="w-5 h-5 shrink-0" />
              <h3 className="text-sm font-bold">Dikkat: Veri Silinecek!</h3>
            </div>
            <p className="text-xs text-[var(--ink-muted)] leading-relaxed">
              <strong>{targetCourseName}</strong> kursundaki tüm adım ve kelime tekrar ilerlemeniz
              kalıcı olarak silinecek. Bu işlem geri alınamaz.
            </p>
            {resetError && (
              <p className="text-xs text-[#C81D25] font-semibold">{resetError}</p>
            )}
            <input
              type="password"
              autoFocus
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Onay için şifreniz"
              className="w-full px-3 py-2 text-xs rounded-md border border-[var(--line-strong)] bg-[var(--bg-paper)] focus:outline-none"
            />
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button
                type="button"
                onClick={() => {
                  setResetModalOpen(false);
                  setPassword('');
                  setResetError(null);
                }}
                className="btn-secondary py-2 text-xs font-medium cursor-pointer"
              >
                Vazgeç
              </button>
              <button
                type="submit"
                disabled={resetLoading}
                className="py-2 text-xs font-bold rounded-md bg-[#C81D25] text-white cursor-pointer"
              >
                {resetLoading ? 'Siliniyor...' : 'Sıfırla'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
