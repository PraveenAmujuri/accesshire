import React from 'react';
import { Bot, Volume2, Mic, Loader2, CheckCircle2 } from 'lucide-react';

const STATE_CONFIG = {
  idle: { label: 'Ready', badgeClass: 'bg-slate-100 text-slate-700 dark:bg-zinc-800 dark:text-zinc-300', Icon: Bot },
  speaking: { label: 'Speaking', badgeClass: 'bg-indigo-100 text-indigo-800 dark:bg-amber-400/20 dark:text-amber-300', Icon: Volume2 },
  listening: { label: 'Listening', badgeClass: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300', Icon: Mic },
  processing: { label: 'Thinking...', badgeClass: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300', Icon: Loader2 },
  completed: { label: 'Completed', badgeClass: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300', Icon: CheckCircle2 },
};

export default function AIAvatar({ state = 'idle', highContrast = false, reducedMotion = false, compact = false }) {
  const cfg = STATE_CONFIG[state] || STATE_CONFIG.idle;
  const Icon = cfg.Icon;
  const isSpeaking = state === 'speaking';
  const isListening = state === 'listening';
  const isProcessing = state === 'processing';

  if (compact) {
    return (
      <div
        className={`rounded-xl border backdrop-blur-md px-3 py-2.5 flex items-center gap-2.5 shadow-lg ${
          highContrast
            ? 'bg-black/95 border-amber-400 text-amber-200'
            : 'bg-slate-900/85 border-white/15 text-white'
        }`}
        aria-label={`AI Interviewer status: ${cfg.label}`}
      >
        <div className="relative flex items-center justify-center shrink-0">
          {!reducedMotion && (isSpeaking || isListening) && (
            <span
              className={`absolute inset-0 rounded-full animate-ping opacity-30 ${
                isSpeaking ? 'bg-indigo-400' : 'bg-emerald-400'
              }`}
            />
          )}
          <div
            className={`relative w-9 h-9 rounded-full flex items-center justify-center border ${
              highContrast
                ? 'bg-black border-amber-400 text-amber-300'
                : isSpeaking
                ? 'bg-indigo-500 border-indigo-300 text-white'
                : isListening
                ? 'bg-emerald-500 border-emerald-300 text-white'
                : 'bg-slate-700 border-slate-500 text-white'
            }`}
          >
            <Icon className={`w-4 h-4 ${isProcessing && !reducedMotion ? 'animate-spin' : ''}`} />
          </div>
        </div>
        <div className="text-left leading-tight min-w-0">
          <div className="text-xs font-bold whitespace-nowrap">AI Interviewer</div>
          <div className="text-[11px] opacity-80 whitespace-nowrap">{cfg.label}</div>
        </div>
      </div>
    );
  }

  return (
    <div
      className={`rounded-2xl border p-5 flex flex-col items-center justify-center gap-4 text-center ${
        highContrast
          ? 'bg-zinc-950 border-amber-400 text-amber-200'
          : 'bg-gradient-to-b from-slate-50 to-white border-slate-200 text-slate-900 shadow-sm'
      }`}
      aria-label={`AI Interviewer status: ${cfg.label}`}
    >
      <div className="relative flex items-center justify-center">
        {!reducedMotion && (isSpeaking || isListening) && (
          <span
            className={`absolute inset-0 rounded-full animate-ping opacity-20 ${
              isSpeaking ? 'bg-indigo-500 dark:bg-amber-400' : 'bg-emerald-500'
            }`}
          />
        )}
        <div
          className={`relative w-20 h-20 rounded-full flex items-center justify-center border-2 transition-colors ${
            highContrast
              ? 'bg-black border-amber-400 text-amber-300'
              : isSpeaking
              ? 'bg-indigo-600 border-indigo-400 text-white'
              : isListening
              ? 'bg-emerald-600 border-emerald-400 text-white'
              : 'bg-slate-800 border-slate-600 text-white'
          }`}
        >
          <Icon className={`w-9 h-9 ${isProcessing && !reducedMotion ? 'animate-spin' : ''}`} />
        </div>
      </div>

      <div className="space-y-1">
        <div className="font-bold text-sm">AccessHire AI Interviewer</div>
        <span className={`inline-flex items-center gap-1.5 px-3 py-0.5 rounded-full text-xs font-semibold ${cfg.badgeClass}`}>
          {cfg.label}
        </span>
      </div>
    </div>
  );
}
