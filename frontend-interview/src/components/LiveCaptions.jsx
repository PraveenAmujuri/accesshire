import React, { useState, useEffect } from 'react';
import { Captions } from 'lucide-react';

export default function LiveCaptions({
  text = '',
  isSpeaking = false,
  speechRate = 1.0,
  enabled = false,
  highContrast = false,
}) {
  const [visibleWords, setVisibleWords] = useState(0);

  useEffect(() => {
    if (!enabled || !text) {
      setVisibleWords(0);
      return;
    }

    const words = text.trim().split(/\s+/);
    if (!isSpeaking) {
      setVisibleWords(words.length);
      return;
    }

    // Progressive timer-based caption synchronization fallback
    setVisibleWords(1);
    const msPerWord = Math.max(120, Math.round(280 / (speechRate || 1.0)));
    const interval = setInterval(() => {
      setVisibleWords((prev) => {
        if (prev >= words.length) {
          clearInterval(interval);
          return words.length;
        }
        return prev + 1;
      });
    }, msPerWord);

    return () => clearInterval(interval);
  }, [text, isSpeaking, speechRate, enabled]);

  if (!enabled || !text) return null;

  const words = text.trim().split(/\s+/);
  const shown = words.slice(0, visibleWords).join(' ');

  return (
    <div
      role="status"
      aria-live="polite"
      className={`rounded-xl border p-3.5 flex items-start gap-2.5 ${
        highContrast
          ? 'bg-black border-amber-400 text-amber-200'
          : 'bg-slate-900 border-slate-700 text-white'
      }`}
    >
      <Captions className="w-4 h-4 shrink-0 mt-0.5 text-amber-400" />
      <p className="leading-relaxed text-sm font-medium">{shown || text}</p>
    </div>
  );
}
