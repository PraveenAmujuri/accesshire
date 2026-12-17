import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Brain,
  CheckCircle2,
  FileText,
  Layers,
  Mic,
  Sliders,
  Sparkles,
  Target,
  Volume2,
} from 'lucide-react';

const INTERVIEW_APP_URL = import.meta.env.VITE_INTERVIEW_APP_URL || 'http://localhost:5174';

export default function HomePage() {
  return (
    <div className="bg-white text-slate-900">
      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-200/80 bg-gradient-to-b from-slate-50 to-white">
        <div className="max-w-6xl mx-auto px-6 py-20 lg:py-28 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-50 border border-indigo-200 text-indigo-700 text-xs font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              <span>AccessHire AI</span>
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 leading-[1.08]">
              Interview practice that adapts to you.
            </h1>
            <p className="text-lg text-slate-600 leading-relaxed max-w-2xl">
              Prepare for your next role with accessible AI-powered mock interviews, adaptive questions,
              personalized feedback, and actionable learning recommendations.
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-2">
              <a
                href={`${INTERVIEW_APP_URL}/register`}
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm shadow-sm transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-600 focus:ring-offset-2"
              >
                <span>Start Practicing</span>
                <ArrowRight className="w-4 h-4" />
              </a>
              <Link
                to="/features"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 font-semibold text-sm transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-600 focus:ring-offset-2"
              >
                <span>Explore Features</span>
              </Link>
            </div>
          </div>

          {/* Product Preview Card */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-slate-200 bg-white shadow-xl shadow-slate-200/60 p-6 space-y-5">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-indigo-600" />
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                    Adaptive Interview Room
                  </span>
                </div>
                <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700">
                  Turn 2 of 5
                </span>
              </div>
              <div className="space-y-2">
                <div className="text-xs font-semibold text-indigo-600">System Design &amp; APIs · Medium</div>
                <p className="text-sm font-semibold text-slate-900 leading-relaxed">
                  How would you design rate limiting for a public REST API to handle burst traffic without
                  blocking legitimate users?
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5 text-xs text-slate-600 space-y-2">
                <div className="flex items-center justify-between font-semibold text-slate-700">
                  <span>Voice &amp; Text Input</span>
                  <span className="text-indigo-600">Untimed Mode</span>
                </div>
                <p className="italic text-slate-500">
                  “A token bucket algorithm allows controlled bursts while enforcing a steady average rate...”
                </p>
              </div>
              <div className="grid grid-cols-3 gap-2 pt-1 text-center">
                <div className="rounded-lg bg-slate-50 p-2 border border-slate-100">
                  <div className="text-[11px] text-slate-500">Evaluation</div>
                  <div className="text-sm font-bold text-slate-900">84/100</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-2 border border-slate-100">
                  <div className="text-[11px] text-slate-500">Next Action</div>
                  <div className="text-sm font-bold text-indigo-600">Level Up</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-2 border border-slate-100">
                  <div className="text-[11px] text-slate-500">Skill Gaps</div>
                  <div className="text-sm font-bold text-slate-900">Tracked</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Product Introduction */}
      <section className="max-w-4xl mx-auto px-6 py-16 text-center space-y-4">
        <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">
          Built for realistic preparation, designed for every candidate
        </h2>
        <p className="text-base text-slate-600 leading-relaxed">
          AccessHire AI combines resume-aware interview planning, adaptive question progression, and
          configurable accessibility controls so you can focus on demonstrating your technical knowledge.
        </p>
      </section>

      {/* Features Section */}
      <section className="max-w-6xl mx-auto px-6 pb-20">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[
            {
              icon: FileText,
              title: 'Personalized Interview Preparation',
              desc: 'Upload your resume and target job description to align interview topics with your background.',
            },
            {
              icon: Brain,
              title: 'Adaptive AI Interview Questions',
              desc: 'Questions dynamically adjust difficulty, follow-ups, and topics based on your responses.',
            },
            {
              icon: Sliders,
              title: 'Accessibility Preferences',
              desc: 'Customize high contrast, font scaling, simplified wording, speech rate, and untimed pacing.',
            },
            {
              icon: CheckCircle2,
              title: 'Answer Evaluation & Feedback',
              desc: 'Receive per-question scoring on technical accuracy, relevance, and depth without style bias.',
            },
            {
              icon: Target,
              title: 'Skill Gap Analysis',
              desc: 'Identify prioritized technical gaps and receive concrete, measurable learning goals.',
            },
            {
              icon: Layers,
              title: 'Interview Reports & History',
              desc: 'Review complete transcripts, topic-wise performance, and past sessions anytime.',
            },
          ].map(({ icon: Icon, title, desc }) => (
            <div
              key={title}
              className="rounded-2xl border border-slate-200 bg-white p-6 space-y-3 hover:border-indigo-200 hover:shadow-sm transition-all"
            >
              <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center">
                <Icon className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900">{title}</h3>
              <p className="text-sm text-slate-600 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="border-y border-slate-200/80 bg-slate-50/70 py-20">
        <div className="max-w-6xl mx-auto px-6 space-y-12">
          <div className="text-center space-y-2">
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">How It Works</h2>
            <p className="text-sm text-slate-600">Four focused steps from setup to actionable learning plan.</p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              { step: '01', title: 'Configure Your Target Job', desc: 'Select your role, paste a job description, or upload your resume.' },
              { step: '02', title: 'Practice an Adaptive Interview', desc: 'Respond via text or voice while questions adapt to your answers.' },
              { step: '03', title: 'Receive Detailed Feedback', desc: 'Review per-turn evaluations and structured overall feedback.' },
              { step: '04', title: 'Improve Your Skills', desc: 'Follow prioritized skill-gap recommendations and practice goals.' },
            ].map((item) => (
              <div key={item.step} className="rounded-2xl bg-white border border-slate-200 p-6 space-y-2">
                <div className="text-xs font-extrabold text-indigo-600 tracking-wider">STEP {item.step}</div>
                <h3 className="text-base font-bold text-slate-900">{item.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Accessibility Section */}
      <section className="max-w-6xl mx-auto px-6 py-20">
        <div className="rounded-2xl border border-slate-200 bg-slate-900 text-white p-8 sm:p-12 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-4">
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight">
              Accessibility built into every step
            </h2>
            <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
              AccessHire AI evaluates technical substance rather than communication style. Natural pauses,
              filler words, and speech disfluencies are never penalized.
            </p>
          </div>
          <div className="lg:col-span-5 grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl bg-slate-800/80 border border-slate-700 p-3.5 flex items-center gap-2.5">
              <Mic className="w-4 h-4 text-indigo-400 shrink-0" />
              <span>Editable Voice &amp; Text Input</span>
            </div>
            <div className="rounded-xl bg-slate-800/80 border border-slate-700 p-3.5 flex items-center gap-2.5">
              <Volume2 className="w-4 h-4 text-indigo-400 shrink-0" />
              <span>Question Read-Aloud (TTS)</span>
            </div>
            <div className="rounded-xl bg-slate-800/80 border border-slate-700 p-3.5 flex items-center gap-2.5">
              <Sliders className="w-4 h-4 text-indigo-400 shrink-0" />
              <span>High Contrast &amp; Font Scaling</span>
            </div>
            <div className="rounded-xl bg-slate-800/80 border border-slate-700 p-3.5 flex items-center gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-indigo-400 shrink-0" />
              <span>Untimed &amp; Simplified Modes</span>
            </div>
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="border-t border-slate-200/80 bg-slate-50 py-16 text-center px-6">
        <div className="max-w-2xl mx-auto space-y-5">
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">
            Ready to start practicing?
          </h2>
          <p className="text-sm sm:text-base text-slate-600">
            Create your account, configure your accessibility preferences, and run your first adaptive mock interview.
          </p>
          <a
            href={`${INTERVIEW_APP_URL}/register`}
            className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm shadow-sm transition-colors"
          >
            <span>Start Practicing</span>
            <ArrowRight className="w-4 h-4" />
          </a>
        </div>
      </section>
    </div>
  );
}
