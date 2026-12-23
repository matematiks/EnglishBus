import { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowLeft, CheckCircle2, Eye, Loader2, Sparkles, Volume2 } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import { playAudioUrl, stopAudio } from '../lib/audio';
import type {
  SentenceCardItem,
  StudyCardItem,
  UnitProgress,
  UserSettings,
} from '../types/api';

interface StudyViewProps {
  courseId: number;
  unitId: number | null;
  mode: 'words' | 'sentences';
  userSettings: UserSettings;
  onBack: () => void;
}

function MiniBusIcon() {
  return (
    <svg width="24" height="15" viewBox="0 0 28 18" fill="none" aria-hidden="true">
      <rect x="1" y="1" width="26" height="13.5" rx="2.5" fill="#C81D25" stroke="#182233" strokeWidth="1.2" />
      <rect x="1" y="7.5" width="26" height="1.8" fill="#F5F1E8" />
      <rect x="3.5" y="3" width="4.5" height="3.2" rx="0.6" fill="#F5F1E8" />
      <rect x="9.5" y="3" width="4.5" height="3.2" rx="0.6" fill="#F5F1E8" />
      <rect x="15.5" y="3" width="4.5" height="3.2" rx="0.6" fill="#F5F1E8" />
      <rect x="21.5" y="3" width="3.5" height="3.2" rx="0.6" fill="#EDE4CE" />
      <rect x="9.5" y="10" width="5" height="3" rx="0.6" fill="#F5F1E8" />
      <rect x="16" y="10" width="5" height="3" rx="0.6" fill="#F5F1E8" />
      <circle cx="7" cy="15.2" r="2.2" fill="#182233" />
      <circle cx="21" cy="15.2" r="2.2" fill="#182233" />
    </svg>
  );
}

function MissingImageStamp() {
  return (
    <svg viewBox="0 0 180 120" className="w-44 h-auto select-none opacity-85" aria-hidden="true">
      {/* Posta / Bilet damga cercevesi */}
      <rect
        x="14"
        y="12"
        width="152"
        height="96"
        rx="8"
        fill="none"
        stroke="var(--line-strong)"
        strokeWidth="1.4"
        strokeDasharray="4 4"
      />
      <line x1="30" y1="88" x2="150" y2="88" stroke="var(--line-strong)" strokeWidth="1.5" strokeDasharray="4 4" />
      {/* 2D Kirmizi Cift Katli Otobus */}
      <g transform="translate(58, 28)">
        <rect x="2" y="4" width="60" height="38" rx="6" fill="#C81D25" stroke="#182233" strokeWidth="1.8" />
        <rect x="2" y="21" width="60" height="3.6" fill="#F5F1E8" />
        <rect x="7" y="9" width="11" height="9" rx="1.5" fill="#F5F1E8" stroke="#182233" strokeWidth="1" />
        <rect x="21" y="9" width="11" height="9" rx="1.5" fill="#F5F1E8" stroke="#182233" strokeWidth="1" />
        <rect x="35" y="9" width="11" height="9" rx="1.5" fill="#F5F1E8" stroke="#182233" strokeWidth="1" />
        <rect x="49" y="9" width="8" height="9" rx="1.5" fill="#EDE4CE" stroke="#182233" strokeWidth="1" />
        <rect x="7" y="26" width="9" height="13" rx="1" fill="#182233" />
        <rect x="20" y="27" width="12" height="8.5" rx="1.5" fill="#F5F1E8" stroke="#182233" strokeWidth="1" />
        <rect x="35" y="27" width="12" height="8.5" rx="1.5" fill="#F5F1E8" stroke="#182233" strokeWidth="1" />
        <rect x="50" y="27" width="7" height="10" rx="1" fill="#EDE4CE" stroke="#182233" strokeWidth="1" />
        <circle cx="60" cy="36" r="2" fill="#F4C44E" />
        <circle cx="17" cy="44" r="5.5" fill="#182233" />
        <circle cx="17" cy="44" r="2.2" fill="#EAE3D5" />
        <circle cx="48" cy="44" r="5.5" fill="#182233" />
        <circle cx="48" cy="44" r="2.2" fill="#EAE3D5" />
      </g>
    </svg>
  );
}

export function StudyView({ courseId, unitId, mode, userSettings, onBack }: StudyViewProps) {
  const [wordCards, setWordCards] = useState<StudyCardItem[]>([]);
  const [sentenceCards, setSentenceCards] = useState<SentenceCardItem[]>([]);
  const [currentStep, setCurrentStep] = useState<number>(1);
  const [activeUnitId, setActiveUnitId] = useState<number | null>(unitId);
  const [unitProgress, setUnitProgress] = useState<UnitProgress | null>(null);
  const [cardIndex, setCardIndex] = useState(0);
  const [batchVersion, setBatchVersion] = useState(0);
  const [isRevealed, setIsRevealed] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [emptyMessage, setEmptyMessage] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [brokenImage, setBrokenImage] = useState(false);
  const [celebrationMsg, setCelebrationMsg] = useState<string | null>(null);
  const [sentencePoolInfo, setSentencePoolInfo] = useState<{
    unlocked: number;
    total: number;
  } | null>(null);
  const [tourSeenCount, setTourSeenCount] = useState(0);

  const completedInStepRef = useRef<number[]>([]);
  const completedSentencesInBatchRef = useRef<number[]>([]);
  const seenSentenceIdsRef = useRef<Set<number>>(new Set());
  const lastSentenceIdRef = useRef<number | null>(null);
  const revealTimerRef = useRef<number | null>(null);
  const lastCelebratedDailyRef = useRef<number>(0);
  const celebrationTimerRef = useRef<number | null>(null);
  const loadSeqRef = useRef<number>(0);
  const isRevealedRef = useRef<boolean>(false);
  const submittingRef = useRef<boolean>(false);

  const flushCompletedSentences = useCallback(() => {
    if (mode !== 'sentences' || completedSentencesInBatchRef.current.length === 0) {
      return;
    }
    const batch = [...completedSentencesInBatchRef.current];
    completedSentencesInBatchRef.current = [];
    void api.practice.complete(courseId, batch).catch(() => {});
  }, [mode, courseId]);

  const handleBack = useCallback(() => {
    flushCompletedSentences();
    onBack();
  }, [flushCompletedSentences, onBack]);

  const audioSpeed =
    mode === 'sentences'
      ? userSettings.sentence_audio_speed || userSettings.audio_speed || 1.0
      : userSettings.audio_speed || 1.0;

  const setRevealed = useCallback((next: boolean) => {
    isRevealedRef.current = next;
    setIsRevealed(next);
  }, []);

  const setSubmittingState = useCallback((next: boolean) => {
    submittingRef.current = next;
    setSubmitting(next);
  }, []);

  const triggerCelebration = useCallback((msg: string) => {
    setCelebrationMsg(msg);
    if (celebrationTimerRef.current !== null) {
      window.clearTimeout(celebrationTimerRef.current);
    }
    celebrationTimerRef.current = window.setTimeout(() => {
      setCelebrationMsg(null);
    }, 3600);
  }, []);

  const clearRevealTimer = useCallback(() => {
    if (revealTimerRef.current !== null) {
      window.clearTimeout(revealTimerRef.current);
      revealTimerRef.current = null;
    }
  }, []);

  const loadBatch = useCallback(
    async (isInitial: boolean, overrideExcludeIds?: number[]) => {
      const reqId = ++loadSeqRef.current;
      if (isInitial) {
        setInitialLoading(true);
        seenSentenceIdsRef.current.clear();
        lastSentenceIdRef.current = null;
        setTourSeenCount(0);
        setEmptyMessage(null);
        setSubmitError(null);
        clearRevealTimer();
        setRevealed(false);
        setBrokenImage(false);
        setCardIndex(0);
        completedInStepRef.current = [];
        completedSentencesInBatchRef.current = [];
      } else {
        setSubmitError(null);
        clearRevealTimer();
      }

      try {
        if (mode === 'words') {
          const res = await api.study.start(courseId, unitId);
          if (reqId !== loadSeqRef.current) return;
          completedInStepRef.current = [];
          setEmptyMessage(
            res.items.length === 0 ? 'Bu durakta çalışılacak kelime bulunamadı.' : null,
          );
          setCurrentStep(res.current_step);
          setActiveUnitId(res.active_unit_id ?? unitId);
          setUnitProgress(res.unit_progress);
          setWordCards(res.items);
          setCardIndex(0);
          setRevealed(false);
          setBrokenImage(false);
          setBatchVersion((v) => v + 1);
        } else {
          const excludeIds = overrideExcludeIds ?? Array.from(seenSentenceIdsRef.current);
          const res = await api.practice.sentences(courseId, 8, excludeIds);
          if (reqId !== loadSeqRef.current) return;
          setSentencePoolInfo(
            typeof res.unlocked_sentence_count === 'number'
              ? {
                  unlocked: res.unlocked_sentence_count,
                  total: res.total_sentence_count ?? res.unlocked_sentence_count,
                }
              : null,
          );
          if (isInitial && typeof res.seen_sentence_count === 'number') {
            setTourSeenCount(res.seen_sentence_count);
          }
          setCardIndex(0);
          setRevealed(false);
          setBrokenImage(false);
          if (res.status === 'insufficient_vocabulary' || res.sentences.length === 0) {
            setSentenceCards([]);
            setEmptyMessage(
              res.message || 'Cümle kurabilmek için önce birkaç kelime çalışmalısınız.',
            );
          } else {
            setEmptyMessage(null);
            setSentenceCards(res.sentences);
            setBatchVersion((v) => v + 1);
          }
        }
      } catch (err) {
        if (reqId !== loadSeqRef.current) return;
        if (err instanceof ApiError) {
          setEmptyMessage(err.message);
        } else {
          setEmptyMessage('Oturum başlatılamadı.');
        }
      } finally {
        if (isInitial && reqId === loadSeqRef.current) {
          setInitialLoading(false);
        }
      }
    },
    [courseId, unitId, mode, clearRevealTimer, setRevealed],
  );

  useEffect(() => {
    void loadBatch(true);
    return () => {
      loadSeqRef.current += 1;
      flushCompletedSentences();
      clearRevealTimer();
      if (celebrationTimerRef.current !== null) {
        window.clearTimeout(celebrationTimerRef.current);
      }
      stopAudio();
    };
  }, [loadBatch, clearRevealTimer, flushCompletedSentences]);

  const activeListLength = mode === 'words' ? wordCards.length : sentenceCards.length;
  const activeWordCard = mode === 'words' ? wordCards[cardIndex] : null;
  const activeSentenceCard = mode === 'sentences' ? sentenceCards[cardIndex] : null;
  const activeImageUrl = activeWordCard?.image_url ?? activeSentenceCard?.image_url ?? null;
  const activeEnAudio = activeWordCard?.audio_en_url ?? activeSentenceCard?.audio_en_url ?? null;
  const activeTrAudio = activeWordCard?.audio_tr_url ?? activeSentenceCard?.audio_tr_url ?? null;
  const englishText = activeWordCard?.english ?? activeSentenceCard?.english ?? '';
  const turkishText = activeWordCard?.turkish ?? activeSentenceCard?.turkish ?? '';

  const playActiveFaceAudio = useCallback(() => {
    if (isRevealed) {
      playAudioUrl(activeTrAudio, turkishText, 'tr-TR', audioSpeed);
    } else {
      playAudioUrl(activeEnAudio, englishText, 'en-US', audioSpeed);
    }
  }, [isRevealed, activeTrAudio, turkishText, activeEnAudio, englishText, audioSpeed]);

  useEffect(() => {
    if (!initialLoading && !emptyMessage && englishText) {
      setBrokenImage(false);
      if (userSettings.auto_play) {
        playAudioUrl(activeEnAudio, englishText, 'en-US', audioSpeed);
      }
    }
  }, [
    initialLoading,
    emptyMessage,
    batchVersion,
    cardIndex,
    englishText,
    activeEnAudio,
    userSettings.auto_play,
    audioSpeed,
  ]);

  const revealAnswer = useCallback(() => {
    if (initialLoading || submittingRef.current || emptyMessage || isRevealedRef.current) return;
    setRevealed(true);
    clearRevealTimer();
    if (userSettings.auto_play) {
      if (activeTrAudio?.startsWith('/api/audio/tts')) {
        playAudioUrl(activeTrAudio, turkishText, 'tr-TR', audioSpeed);
      } else {
        revealTimerRef.current = window.setTimeout(() => {
          playAudioUrl(activeTrAudio, turkishText, 'tr-TR', audioSpeed);
        }, 300);
      }
    }
  }, [
    initialLoading,
    emptyMessage,
    setRevealed,
    clearRevealTimer,
    activeTrAudio,
    turkishText,
    userSettings.auto_play,
    audioSpeed,
  ]);

  const submitWordsCompletion = useCallback(async () => {
    if (submittingRef.current) return;
    setSubmittingState(true);
    setSubmitError(null);
    try {
      const res = await api.study.complete(
        courseId,
        completedInStepRef.current,
        currentStep,
        unitId,
      );
      if (res.unlocked_next_unit) {
        triggerCelebration('Tebrikler! Bir sonraki durağın kilidi açıldı.');
      } else if (
        userSettings.daily_goal > 0 &&
        res.daily_new_count > 0 &&
        res.daily_new_count !== lastCelebratedDailyRef.current &&
        res.daily_new_count % userSettings.daily_goal === 0
      ) {
        lastCelebratedDailyRef.current = res.daily_new_count;
        triggerCelebration(
          `Harika! Bugünkü ${userSettings.daily_goal} kelime hedefine ulaştın (${res.daily_new_count}).`,
        );
      }
      await loadBatch(false);
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : 'İlerleme kaydedilirken hata oluştu.',
      );
    } finally {
      setSubmittingState(false);
    }
  }, [
    courseId,
    currentStep,
    unitId,
    userSettings.daily_goal,
    triggerCelebration,
    loadBatch,
    setSubmittingState,
  ]);

  const handleComplete = useCallback(async () => {
    if (initialLoading || submittingRef.current || emptyMessage || !isRevealedRef.current) return;
    clearRevealTimer();

    if (mode === 'words' && activeWordCard) {
      if (!completedInStepRef.current.includes(activeWordCard.word_id)) {
        completedInStepRef.current.push(activeWordCard.word_id);
      }

      if (
        activeWordCard.type === 'NEW' &&
        unitProgress &&
        (activeUnitId === null || activeWordCard.unit_id === activeUnitId)
      ) {
        setUnitProgress({
          ...unitProgress,
          seen: Math.min(unitProgress.total, unitProgress.seen + 1),
        });
      }

      if (cardIndex + 1 < wordCards.length) {
        setBrokenImage(false);
        setRevealed(false);
        setCardIndex((prev) => prev + 1);
        return;
      }

      await submitWordsCompletion();
    } else if (mode === 'sentences') {
      if (activeSentenceCard && typeof activeSentenceCard.id === 'number') {
        seenSentenceIdsRef.current.add(activeSentenceCard.id);
        lastSentenceIdRef.current = activeSentenceCard.id;
        if (!completedSentencesInBatchRef.current.includes(activeSentenceCard.id)) {
          completedSentencesInBatchRef.current.push(activeSentenceCard.id);
        }
        const isNewSentence =
          activeSentenceCard.card_type === 'NEW' ||
          (activeSentenceCard.card_type === undefined &&
            (activeSentenceCard.seen_count ?? 0) === 0);
        if (isNewSentence) {
          setTourSeenCount((prev) => prev + 1);
        }
      }

      if (cardIndex + 1 < sentenceCards.length) {
        setBrokenImage(false);
        setRevealed(false);
        setCardIndex((prev) => prev + 1);
        return;
      }

      setSubmittingState(true);
      try {
        if (completedSentencesInBatchRef.current.length > 0) {
          const batchToSave = [...completedSentencesInBatchRef.current];
          completedSentencesInBatchRef.current = [];
          try {
            await api.practice.complete(courseId, batchToSave);
          } catch {
            // Transient save error should not block advancing to the next batch
          }
        }
        const unlocked = sentencePoolInfo?.unlocked ?? 0;
        if (unlocked > 0 && seenSentenceIdsRef.current.size >= unlocked) {
          triggerCelebration(
            `Harika! Açık ${unlocked} cümlenin tamamını çalıştın. Yeni tur başlıyor!`,
          );
          const avoidImmediate =
            unlocked > 1 && lastSentenceIdRef.current !== null
              ? [lastSentenceIdRef.current]
              : [];
          await loadBatch(false, avoidImmediate);
          seenSentenceIdsRef.current.clear();
        } else {
          await loadBatch(false, Array.from(seenSentenceIdsRef.current));
        }
      } finally {
        setSubmittingState(false);
      }
    }
  }, [
    initialLoading,
    emptyMessage,
    clearRevealTimer,
    mode,
    courseId,
    activeWordCard,
    activeSentenceCard,
    unitProgress,
    activeUnitId,
    cardIndex,
    wordCards.length,
    sentenceCards.length,
    sentencePoolInfo,
    submitWordsCompletion,
    triggerCelebration,
    loadBatch,
    setRevealed,
    setSubmittingState,
  ]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      const target = e.target as HTMLElement | null;
      if (target?.dataset?.navBack === 'true' && (e.code === 'Space' || e.code === 'Enter')) {
        return;
      }
      if (e.code === 'Space') {
        e.preventDefault();
        if (e.repeat) return;
        if (!isRevealedRef.current) revealAnswer();
      } else if (e.code === 'Enter') {
        e.preventDefault();
        if (e.repeat) return;
        if (submitError) {
          void submitWordsCompletion();
        } else if (isRevealedRef.current) {
          void handleComplete();
        } else {
          revealAnswer();
        }
      } else if (e.key.toLowerCase() === 'r') {
        if (!initialLoading && !emptyMessage) {
          playActiveFaceAudio();
        }
      } else if (e.code === 'Escape') {
        handleBack();
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [
    revealAnswer,
    handleComplete,
    submitWordsCompletion,
    submitError,
    playActiveFaceAudio,
    initialLoading,
    emptyMessage,
    handleBack,
  ]);

  const unlockedCount = sentencePoolInfo?.unlocked ?? activeListLength;
  const totalMetric =
    mode === 'words'
      ? unitProgress?.total || Math.max(activeListLength, 1)
      : Math.max(unlockedCount, 1);
  const currentMetric =
    mode === 'words'
      ? unitProgress
        ? unitProgress.seen
        : Math.min(cardIndex + 1, totalMetric)
      : Math.min(tourSeenCount + 1, totalMetric);
  const progressPct = Math.min(100, Math.round((currentMetric / totalMetric) * 100));
  const busOffsetPct = Math.min(96, Math.max(4, progressPct));
  const activeDisplayText = isRevealed ? turkishText : englishText;
  const sentenceHeadingClass =
    activeDisplayText.length > 44
      ? 'text-lg md:text-xl'
      : activeDisplayText.length > 26
        ? 'text-xl md:text-2xl'
        : 'text-2xl md:text-3xl';

  return (
    <div className="study-viewport fixed inset-0 flex flex-col items-center justify-between overflow-hidden">
      {celebrationMsg && (
        <div
          className="fixed top-4 left-1/2 -translate-x-1/2 z-50 px-4 py-2 rounded-full border shadow-md text-xs font-bold flex items-center gap-2 animate-bounce"
          style={{
            backgroundColor: 'var(--park)',
            color: '#F5F1E8',
            borderColor: '#182233',
          }}
        >
          <Sparkles className="w-4 h-4 text-[#F4C44E]" />
          <span>{celebrationMsg}</span>
        </div>
      )}
      {/* 1. ÜST ALAN (9dvh): ← Geri + Minik Otobüs Hatlı Progress Bar + Sayaç */}
      <div className="h-[9dvh] w-full flex items-end justify-center pb-1.5">
        <div style={{ width: 'var(--card-w)' }} className="flex flex-col gap-1.5">
          <button
            type="button"
            data-nav-back="true"
            onClick={handleBack}
            className="text-[var(--ink-muted)] hover:text-[var(--ink)] p-2 -ml-2 cursor-pointer self-start inline-flex items-center"
            aria-label="Haritaya dön"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>

          <div className="w-full flex items-center gap-3">
            <div className="relative flex-1 h-4 flex items-center">
              <div className="h-1.5 w-full rounded-full bg-[var(--bg-subtle)] overflow-hidden">
                <div
                  className="h-full rounded-full transition-all duration-300"
                  style={{ width: `${progressPct}%`, background: 'var(--park)' }}
                />
              </div>
              <div
                className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 transition-all duration-300 pointer-events-none"
                style={{ left: `${busOffsetPct}%` }}
              >
                <MiniBusIcon />
              </div>
            </div>
            <span className="text-xs font-mono-num text-[var(--ink-muted)] shrink-0">
              {currentMetric}/{totalMetric}
              {mode === 'words' && !initialLoading && !emptyMessage && activeListLength > 0
                ? ` · ${cardIndex + 1}/${activeListLength}`
                : ''}
              {mode === 'sentences' && !initialLoading && !emptyMessage && unlockedCount > 0
                ? ' cümle'
                : ''}
            </span>
          </div>
        </div>
      </div>

      {/* 2. ORTA ALAN: Kağıt & Mürekkep Bilet Kartı (Altın Oran) */}
      <div className="flex-1 w-full flex items-center justify-center min-h-0">
        {initialLoading ? (
          <div
            style={{ width: 'var(--card-w)', height: 'var(--card-h)' }}
            className="study-ticket-card rounded-[1.25rem] flex items-center justify-center text-sm text-[var(--ink-muted)]"
          >
            Yükleniyor...
          </div>
        ) : emptyMessage ? (
          <div
            style={{ width: 'var(--card-w)', height: 'var(--card-h)' }}
            className="study-ticket-card rounded-[1.25rem] p-6 flex flex-col items-center justify-center text-center space-y-4"
          >
            <p className="text-sm text-[var(--ink-muted)] leading-relaxed">{emptyMessage}</p>
            <button type="button" onClick={onBack} className="btn-primary px-5 py-2.5 text-sm font-semibold cursor-pointer">
              Haritaya Dön
            </button>
          </div>
        ) : (
          <div
            style={{ width: 'var(--card-w)', height: 'var(--card-h)' }}
            className="study-ticket-card rounded-[1.25rem] p-4 sm:p-5 flex flex-col justify-between shrink-0 overflow-hidden"
          >
            {/* Görsel Alanı: İç içe iki çerçeve, 1:1 kare ve dört kenarda eşit boşluk */}
            {userSettings.show_images ? (
              <div
                className="aspect-square w-full shrink-0 flex items-center justify-center rounded-xl bg-[var(--bg-paper)] border border-[var(--line)] overflow-hidden p-3 sm:p-4 cursor-pointer"
                onClick={playActiveFaceAudio}
              >
                {activeImageUrl && !brokenImage ? (
                  <img
                    key={`${batchVersion}-${cardIndex}-${activeImageUrl}`}
                    src={activeImageUrl}
                    alt={englishText}
                    className="w-full h-full object-contain rounded-lg block"
                    onError={() => setBrokenImage(true)}
                  />
                ) : (
                  <MissingImageStamp />
                )}
              </div>
            ) : (
              <div
                className="aspect-square w-full shrink-0 flex flex-col items-center justify-center rounded-xl bg-[var(--bg-paper)] border border-dashed border-[var(--line-strong)] p-4 cursor-pointer text-center gap-2"
                onClick={playActiveFaceAudio}
              >
                <Volume2 className="w-7 h-7 text-[var(--ink-muted)]" />
                <span className="text-xs font-mono-num text-[var(--ink-muted)]">
                  Görsel gizli · Dinlemek için dokun
                </span>
              </div>
            )}

            {/* Kesikli Bilet Ayırıcısı + Metin & Aksiyon */}
            <div className="mt-4 pt-4 border-t border-dashed border-[var(--line-strong)] flex-1 min-h-0 flex flex-col justify-between gap-3">
              <div
                className="text-center cursor-pointer flex-1 flex flex-col items-center justify-center gap-1.5"
                onClick={playActiveFaceAudio}
              >
                <p
                  className={`text-sm font-bold text-[var(--ink-muted)] transition-opacity duration-200 min-h-[1.25rem] line-clamp-2 break-words ${
                    mode === 'words'
                      ? 'uppercase tracking-[0.18em]'
                      : 'normal-case tracking-normal'
                  } ${isRevealed ? 'opacity-100' : 'opacity-0'}`}
                >
                  {englishText}
                </p>

                <h1
                  key={
                    isRevealed
                      ? `tr-${batchVersion}-${cardIndex}`
                      : `en-${batchVersion}-${cardIndex}`
                  }
                  className={`animate-text-swap font-extrabold tracking-tight leading-snug break-words max-w-full ${
                    mode === 'words'
                      ? isRevealed
                        ? 'text-3xl md:text-4xl'
                        : 'text-4xl md:text-5xl'
                      : sentenceHeadingClass
                  }`}
                  style={{ color: isRevealed ? 'var(--accent)' : 'var(--ink)' }}
                >
                  {activeDisplayText}
                </h1>
              </div>

              {submitError ? (
                <div className="space-y-2">
                  <p className="text-xs text-[#C81D25] text-center font-medium">{submitError}</p>
                  <button
                    type="button"
                    onClick={() => void submitWordsCompletion()}
                    className="btn-primary w-full h-12 rounded-xl font-bold text-sm cursor-pointer"
                  >
                    Tekrar Dene
                  </button>
                </div>
              ) : submitting ? (
                <button
                  type="button"
                  disabled
                  className="w-full h-14 rounded-xl bg-[var(--bg-subtle)] text-[var(--ink-muted)] font-bold text-base flex items-center justify-center cursor-wait"
                >
                  <Loader2 className="w-5 h-5 animate-spin" />
                </button>
              ) : !isRevealed ? (
                <button
                  type="button"
                  onClick={revealAnswer}
                  className="w-full h-14 rounded-xl font-bold text-base tracking-wide cursor-pointer inline-flex items-center justify-center gap-2 transition-transform active:scale-[0.99]"
                  style={{ backgroundColor: 'var(--ink)', color: 'var(--bg-paper)' }}
                >
                  <span>GÖSTER</span>
                  <Eye className="w-5 h-5" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => void handleComplete()}
                  className="w-full h-14 rounded-xl text-white font-bold text-base tracking-wide cursor-pointer inline-flex items-center justify-center gap-2 transition-transform active:scale-[0.99]"
                  style={{ backgroundColor: 'var(--park)' }}
                >
                  <span>TAMAMLADIM</span>
                  <CheckCircle2 className="w-5 h-5" />
                </button>
              )}
            </div>
          </div>
        )}
      </div>

      {/* 3. ALT KISAYOL İPUCU (3.5dvh) */}
      <div className="h-[3.5dvh] flex items-center justify-center px-2">
        <span className="text-[10px] font-mono-num text-[var(--ink-muted)] opacity-75">
          <span className="sm:hidden">Görsele dokun: Sesi tekrar dinle</span>
          <span className="hidden sm:inline">Space/Enter: Göster·Tamamla · R: Ses · Esc: Harita</span>
        </span>
      </div>
    </div>
  );
}
