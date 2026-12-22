import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Video, VideoOff, ShieldCheck, AlertCircle } from 'lucide-react';

export default function WebcamPreview({ highContrast = false, large = false, overlay = null }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [enabled, setEnabled] = useState(false);
  const [error, setError] = useState('');

  const stopCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setEnabled(false);
  }, []);

  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, [stopCamera]);

  useEffect(() => {
    if (enabled && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.play().catch(() => {});
    }
  }, [enabled]);

  const startCamera = async () => {
    setError('');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError('Camera preview is not supported in this browser.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      streamRef.current = stream;
      setEnabled(true);
    } catch {
      setError('Camera permission denied or unavailable. You can continue without a camera.');
      setEnabled(false);
    }
  };

  return (
    <div
      className={`rounded-2xl border p-4 space-y-3 ${
        highContrast ? 'bg-zinc-950 border-amber-400 text-amber-200' : 'bg-white border-slate-200 text-slate-900 shadow-sm'
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider">Candidate Camera</span>
        <button
          type="button"
          onClick={enabled ? stopCamera : startCamera}
          aria-label={enabled ? 'Disable Camera Preview' : 'Enable Camera Preview'}
          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
            enabled
              ? 'border-rose-300 text-rose-600 hover:bg-rose-50 dark:border-rose-700 dark:text-rose-300'
              : highContrast
              ? 'border-amber-400 text-amber-300 hover:bg-amber-400 hover:text-black'
              : 'border-indigo-300 text-indigo-700 hover:bg-indigo-50'
          }`}
        >
          {enabled ? <VideoOff className="w-3.5 h-3.5" /> : <Video className="w-3.5 h-3.5" />}
          <span>{enabled ? 'Turn Off Camera' : 'Enable Camera'}</span>
        </button>
      </div>

      <div className={`relative aspect-video w-full rounded-xl overflow-hidden bg-slate-900 flex items-center justify-center ${large ? 'min-h-[280px]' : ''}`}>
        <video
          ref={videoRef}
          autoPlay
          muted
          playsInline
          className={enabled ? 'w-full h-full object-cover scale-x-[-1]' : 'hidden'}
        />
        {!enabled && (
          <div className="text-sm text-slate-400 px-6 text-center max-w-xs">
            Camera preview is off (optional). Click &ldquo;Enable Camera&rdquo; to preview locally.
          </div>
        )}
        {overlay && (
          <div className="hidden sm:block absolute top-3 right-3 z-10">
            {overlay}
          </div>
        )}
      </div>

      {error && (
        <div className="flex items-start gap-1.5 text-xs text-rose-600 dark:text-rose-300">
          <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <div className="flex items-center gap-1.5 text-[11px] opacity-75">
        <ShieldCheck className="w-3.5 h-3.5 shrink-0" />
        <span>Local preview only — never recorded, uploaded, or analyzed.</span>
      </div>
    </div>
  );
}
