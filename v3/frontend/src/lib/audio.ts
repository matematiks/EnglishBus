let currentAudio: HTMLAudioElement | null = null;
let playGeneration = 0;

export function stopAudio(): void {
  playGeneration += 1;
  if (currentAudio) {
    try {
      currentAudio.onended = null;
      currentAudio.onerror = null;
      currentAudio.pause();
      currentAudio.currentTime = 0;
    } catch {
      // Ses durdurma hatasi yoksayilir
    }
    currentAudio = null;
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    try {
      window.speechSynthesis.cancel();
    } catch {
      // SpeechSynthesis iptal hatasi yoksayilir
    }
  }
}

export function speakTTS(text: string, lang: string = 'en-US', rate: number = 1.0): void {
  if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text) return;
  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    utterance.rate = Math.max(0.5, Math.min(2.0, rate * 0.95));
    window.speechSynthesis.speak(utterance);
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

  if (!url) {
    if (fallbackText) speakTTS(fallbackText, fallbackLang, safeRate);
    return;
  }

  try {
    const audio = new Audio(url);
    audio.playbackRate = safeRate;
    currentAudio = audio;
    audio.onerror = () => {
      if (gen === playGeneration && fallbackText) {
        speakTTS(fallbackText, fallbackLang, safeRate);
      }
    };
    const playPromise = audio.play();
    if (playPromise && typeof playPromise.catch === 'function') {
      playPromise.catch((err: unknown) => {
        if (gen !== playGeneration) return;
        const errName =
          err && typeof err === 'object' && 'name' in err
            ? String((err as { name?: unknown }).name ?? '')
            : '';
        if (errName === 'AbortError') return;
        if (fallbackText) speakTTS(fallbackText, fallbackLang, safeRate);
      });
    }
  } catch {
    if (gen === playGeneration && fallbackText) speakTTS(fallbackText, fallbackLang, safeRate);
  }
}
