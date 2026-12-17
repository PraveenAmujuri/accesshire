export function isSpeechRecognitionSupported(win = typeof window !== 'undefined' ? window : undefined) {
  if (!win) return false;
  return Boolean(win.SpeechRecognition || win.webkitSpeechRecognition);
}

export function isSpeechSynthesisSupported(win = typeof window !== 'undefined' ? window : undefined) {
  if (!win) return false;
  return Boolean(win.speechSynthesis && typeof win.SpeechSynthesisUtterance === 'function');
}

export function createSpeechRecognizer({
  onResult,
  onInterimResult,
  onError,
  onStatusChange,
  lang = 'en-US',
  win = typeof window !== 'undefined' ? window : undefined,
} = {}) {
  if (!isSpeechRecognitionSupported(win)) {
    return {
      supported: false,
      start: () => onStatusChange?.('unsupported'),
      pause: () => {},
      resume: () => {},
      stop: () => {},
    };
  }

  const SpeechRecognitionCtor = win.SpeechRecognition || win.webkitSpeechRecognition;
  const recognition = new SpeechRecognitionCtor();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.lang = lang;

  let manuallyPaused = false;

  recognition.onstart = () => {
    onStatusChange?.('recording');
  };

  recognition.onresult = (event) => {
    let finalTranscript = '';
    let interimTranscript = '';
    for (let i = event.resultIndex; i < event.results.length; i += 1) {
      const text = event.results[i][0].transcript;
      if (event.results[i].isFinal) {
        finalTranscript += text + ' ';
      } else {
        interimTranscript += text + ' ';
      }
    }
    const cleanedFinal = finalTranscript.trim();
    const cleanedInterim = interimTranscript.trim();
    if (cleanedFinal) {
      onInterimResult?.('');
      onResult?.(cleanedFinal);
    } else {
      onInterimResult?.(cleanedInterim);
    }
  };

  recognition.onerror = (event) => {
    onError?.(event.error || 'speech-recognition-error');
    onStatusChange?.('error');
  };

  recognition.onend = () => {
    if (manuallyPaused) {
      onStatusChange?.('paused');
    } else {
      onStatusChange?.('idle');
    }
  };

  return {
    supported: true,
    start: () => {
      manuallyPaused = false;
      try {
        recognition.start();
      } catch (err) {
        onError?.(err.message || 'Could not start speech recognition.');
        onStatusChange?.('error');
      }
    },
    pause: () => {
      manuallyPaused = true;
      try {
        recognition.stop();
        onStatusChange?.('paused');
      } catch {
        onStatusChange?.('paused');
      }
    },
    resume: () => {
      manuallyPaused = false;
      try {
        recognition.start();
      } catch (err) {
        onError?.(err.message || 'Could not resume speech recognition.');
        onStatusChange?.('error');
      }
    },
    stop: () => {
      manuallyPaused = false;
      try {
        recognition.stop();
      } finally {
        onStatusChange?.('idle');
      }
    },
  };
}

export function createSpeechSynthesizer({
  onStatusChange,
  onError,
  win = typeof window !== 'undefined' ? window : undefined,
} = {}) {
  if (!isSpeechSynthesisSupported(win)) {
    return {
      supported: false,
      speak: () => onStatusChange?.('unsupported'),
      pause: () => {},
      resume: () => {},
      stop: () => {},
    };
  }

  const synth = win.speechSynthesis;

  return {
    supported: true,
    speak: (text, rate = 1.0) => {
      if (!text) return;
      try {
        synth.cancel();
        const utterance = new win.SpeechSynthesisUtterance(text);
        utterance.rate = Math.min(2.0, Math.max(0.5, Number(rate) || 1.0));
        utterance.onstart = () => onStatusChange?.('speaking');
        utterance.onpause = () => onStatusChange?.('paused');
        utterance.onresume = () => onStatusChange?.('speaking');
        utterance.onend = () => onStatusChange?.('idle');
        utterance.onerror = (e) => {
          onError?.(e.error || 'speech-synthesis-error');
          onStatusChange?.('error');
        };
        synth.speak(utterance);
        onStatusChange?.('speaking');
      } catch (err) {
        onError?.(err.message || 'Could not speak question.');
        onStatusChange?.('error');
      }
    },
    pause: () => {
      if (synth.speaking && !synth.paused) {
        synth.pause();
        onStatusChange?.('paused');
      }
    },
    resume: () => {
      if (synth.paused) {
        synth.resume();
        onStatusChange?.('speaking');
      }
    },
    stop: () => {
      synth.cancel();
      onStatusChange?.('idle');
    },
  };
}
