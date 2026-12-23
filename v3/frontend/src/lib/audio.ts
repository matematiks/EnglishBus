let currentAudio: HTMLAudioElement | null = null;
let currentUtterance: SpeechSynthesisUtterance | null = null;
let playGeneration = 0;
let pendingFallbackTimer: number | null = null;
let speakTimer: number | null = null;
let dynamicTtsBrokenUntil = 0;

const DYNAMIC_TTS_COOLDOWN_MS = 5 * 60 * 1000;
const DYNAMIC_TTS_STALL_TIMEOUT_MS = 3500;

function clearPendingFallbackTimer(): void {
  if (pendingFallbackTimer !== null) {
    window.clearTimeout(pendingFallbackTimer);
    pendingFallbackTimer = null;
  }
}

function clearSpeakTimer(): void {
  if (speakTimer !== null) {
    window.clearTimeout(speakTimer);
    speakTimer = null;
  }
}

export function stopAudio(): void {
  playGeneration += 1;
  clearPendingFallbackTimer();
  clearSpeakTimer();
  currentUtterance = null;
  if (currentAudio) {
    try {
      currentAudio.onended = null;
      currentAudio.onerror = null;
      currentAudio.onplaying = null;
      currentAudio.oncanplay = null;
      currentAudio.pause();
      currentAudio.currentTime = 0;
    } catch {
      // Ses durdurma hatasi yoksayilir
    }
    currentAudio = null;
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    try {
      const synth = window.speechSynthesis;
      if (synth.speaking || synth.pending) {
        synth.cancel();
      }
    } catch {
      // SpeechSynthesis iptal hatasi yoksayilir
    }
  }
}

function pickBestVoice(lang: string): SpeechSynthesisVoice | null {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return null;
  try {
    const voices = window.speechSynthesis.getVoices();
    if (!voices.length) return null;
    const target = lang.toLowerCase();
    const prefix = target.split('-')[0];
    const score = (v: SpeechSynthesisVoice): number => {
      const vLang = (v.lang || '').toLowerCase();
      let s = 0;
      if (vLang === target) s += 100;
      else if (vLang.startsWith(prefix)) s += 60;
      else return -1;
      if (v.localService) s += 30;
      const name = (v.name || '').toLowerCase();
      if (/natural|neural|samantha|yelda|ava|allison|alex/.test(name)) s += 8;
      if (/novelty|bells|boing|zarvox|whisper|trinoids|albert/.test(name)) s -= 40;
      return s;
    };
    let best: SpeechSynthesisVoice | null = null;
    let bestScore = -1;
    for (const v of voices) {
      const sc = score(v);
      if (sc > bestScore) {
        bestScore = sc;
        best = v;
      }
    }
    return best;
  } catch {
    return null;
  }
}

export function speakTTS(text: string, lang: string = 'en-US', rate: number = 1.0): void {
  if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text) return;
  try {
    const synth = window.speechSynthesis;
    clearSpeakTimer();
    const gen = playGeneration;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    const voice = pickBestVoice(lang);
    if (voice) utterance.voice = voice;
    utterance.rate = Math.max(0.5, Math.min(2.0, rate * 0.95));
    utterance.onend = () => {
      if (currentUtterance === utterance) currentUtterance = null;
    };
    utterance.onerror = () => {
      if (currentUtterance === utterance) currentUtterance = null;
    };
    currentUtterance = utterance;

    if (synth.paused) {
      synth.resume();
    }

    if (synth.speaking || synth.pending) {
      synth.cancel();
      speakTimer = window.setTimeout(() => {
        speakTimer = null;
        if (gen !== playGeneration) return;
        try {
          if (synth.paused) synth.resume();
          synth.speak(utterance);
        } catch {
          // TTS fallback hatasi akisi bozmaz
        }
      }, 60);
    } else {
      synth.speak(utterance);
    }
  } catch {
    // TTS fallback hatasi akisi bozmaz
  }
}

export function playAudioUrl(
  url: string | null | undefined,
  fallbackText?: string,
  fallbackLang: string = 'en-US',
  rate: number = 1.0,
): void {
  stopAudio();
  const gen = playGeneration;
  const safeRate = Math.max(0.5, Math.min(2.0, rate));
  const isDynamicTts = Boolean(url && url.startsWith('/api/audio/tts'));

  // Dinamik TTS yakin zamanda 502/429 verdiyse veya URL bossa senkron tarayici TTS kullan
  if (!url || (isDynamicTts && Date.now() < dynamicTtsBrokenUntil)) {
    if (fallbackText) speakTTS(fallbackText, fallbackLang, safeRate);
    return;
  }

  let fellBack = false;
  const triggerFallback = (markDynamicBroken: boolean) => {
    if (gen !== playGeneration || fellBack) return;
    fellBack = true;
    clearPendingFallbackTimer();
    if (markDynamicBroken && isDynamicTts) {
      dynamicTtsBrokenUntil = Date.now() + DYNAMIC_TTS_COOLDOWN_MS;
    }
    if (currentAudio) {
      try {
        currentAudio.onended = null;
        currentAudio.onerror = null;
        currentAudio.onplaying = null;
        currentAudio.oncanplay = null;
        currentAudio.pause();
      } catch {
        // yoksay
      }
      currentAudio = null;
    }
    if (fallbackText) speakTTS(fallbackText, fallbackLang, safeRate);
  };

  try {
    const audio = new Audio(url);
    audio.playbackRate = safeRate;
    currentAudio = audio;
    audio.onplaying = () => {
      if (gen === playGeneration) clearPendingFallbackTimer();
    };
    audio.oncanplay = () => {
      if (gen === playGeneration) clearPendingFallbackTimer();
    };
    audio.onerror = () => {
      triggerFallback(true);
    };

    if (isDynamicTts) {
      pendingFallbackTimer = window.setTimeout(() => {
        triggerFallback(true);
      }, DYNAMIC_TTS_STALL_TIMEOUT_MS);
    }

    const playPromise = audio.play();
    if (playPromise && typeof playPromise.catch === 'function') {
      playPromise.catch((err: unknown) => {
        if (gen !== playGeneration) return;
        const errName =
          err && typeof err === 'object' && 'name' in err
            ? String((err as { name?: unknown }).name ?? '')
            : '';
        if (errName === 'AbortError') return;
        triggerFallback(true);
      });
    }
  } catch {
    triggerFallback(true);
  }
}
