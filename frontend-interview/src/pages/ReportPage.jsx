import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { CheckCircle, AlertTriangle, BookOpen, ArrowLeft, Loader2, Clock, CheckCircle2, AlertCircle } from 'lucide-react';
import { interviewApi } from '../api/interviewApi';

export default function ReportPage() {
  const { id } = useParams();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    const fetchReport = async () => {
      setLoading(true);
      try {
        const data = await interviewApi.getReport(id);
        setReport(data);
      } catch (err) {
        setErrorMessage(err.message || 'Unable to load interview report.');
      } finally {
        setLoading(false);
      }
    };

    if (id) {
      fetchReport();
    }
  }, [id]);

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-20 text-center space-y-4">
        <Loader2 className="w-8 h-8 animate-spin mx-auto text-indigo-600 dark:text-amber-400" />
        <p className="text-sm opacity-70">Loading session summary & transcript...</p>
      </div>
    );
  }

  if (errorMessage || !report) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-16 space-y-4 text-center">
        <div className="p-6 bg-rose-50 border border-rose-200 rounded-2xl text-rose-800 space-y-3">
          <AlertCircle className="w-8 h-8 text-rose-600 mx-auto" />
          <h2 className="text-lg font-bold">Report Unavailable</h2>
          <p className="text-sm">{errorMessage || 'Session not found.'}</p>
          <div className="pt-2">
            <Link
              to="/dashboard"
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-indigo-600 text-white hover:bg-indigo-700"
            >
              Return to Dashboard
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const isCompleted = report.status === 'completed';

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Top navigation */}
      <div className="flex items-center justify-between">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-amber-400 hover:underline"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Dashboard</span>
        </Link>
        <span className={`text-xs px-3 py-1 rounded-full font-semibold ${
          isCompleted
            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
            : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
        }`}>
          {isCompleted ? 'Session Completed' : 'Session In Progress'}
        </span>
      </div>

      {/* Header */}
      <div className="space-y-1">
        <h1 className="text-3xl font-black">Interview Session Summary</h1>
        <p className="text-sm opacity-70">
          Target Role: <strong>{report.job_title}</strong> • Session ID: <code className="text-xs bg-slate-100 dark:bg-zinc-800 px-1.5 py-0.5 rounded">{report.session_id}</code>
        </p>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-6 bg-white dark:bg-zinc-900 border border-slate-200 dark:border-amber-400/30 rounded-2xl space-y-1">
          <span className="text-xs font-bold uppercase opacity-60">Answered Questions</span>
          <div className="text-3xl font-black text-indigo-600 dark:text-amber-400">
            {report.completed_turns} / {report.total_questions}
          </div>
          <span className="text-xs opacity-70 block">
            {isCompleted ? 'All scheduled turns completed' : 'Session ended before completion'}
          </span>
        </div>

        <div className="p-6 bg-white dark:bg-zinc-900 border border-slate-200 dark:border-amber-400/30 rounded-2xl space-y-1">
          <span className="text-xs font-bold uppercase opacity-60">Status</span>
          <div className="text-2xl font-bold capitalize pt-1">
            {report.status.replace('_', ' ')}
          </div>
          <span className="text-xs opacity-70 block">
            Recorded at {report.created_at ? new Date(report.created_at).toLocaleTimeString() : 'N/A'}
          </span>
        </div>

        <div className="p-6 bg-white dark:bg-zinc-900 border border-slate-200 dark:border-amber-400/30 rounded-2xl space-y-1">
          <span className="text-xs font-bold uppercase opacity-60">Accessibility Config</span>
          <div className="text-sm font-semibold pt-1 space-y-0.5">
            <div>Simplified Language: {report.accessibility_settings?.simplified_language ? 'Yes' : 'No'}</div>
            <div>Untimed Mode: {report.accessibility_settings?.extended_time ? 'Active' : 'Off'}</div>
          </div>
        </div>
      </div>

      {/* Q&A Transcript */}
      <div className="bg-white dark:bg-zinc-900 border border-slate-200 dark:border-amber-400/30 rounded-2xl p-6 sm:p-8 space-y-6">
        <div className="flex items-center justify-between border-b pb-4 border-slate-200 dark:border-zinc-800">
          <div>
            <h2 className="text-xl font-bold">Interview Transcript</h2>
            <p className="text-xs opacity-70">Review the technical questions delivered and your recorded text responses</p>
          </div>
          <span className="text-xs font-semibold px-2.5 py-1 bg-slate-100 dark:bg-zinc-800 rounded-lg">
            {report.transcript?.length || 0} Questions
          </span>
        </div>

        <div className="space-y-6">
          {report.transcript && report.transcript.length > 0 ? (
            report.transcript.map((item, index) => (
              <div key={index} className="p-5 rounded-2xl border border-slate-200 dark:border-zinc-800 space-y-3 bg-slate-50/50 dark:bg-zinc-950/40">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-amber-400">
                    Question {item.turn_index} • {item.topic_name}
                  </span>
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-slate-200 dark:bg-zinc-800 capitalize">
                    {item.difficulty}
                  </span>
                </div>

                <div className="text-base font-semibold text-slate-900 dark:text-white leading-relaxed">
                  {item.question_text}
                </div>

                {item.simplified_question_text && (
                  <div className="text-xs text-slate-500 dark:text-zinc-400 italic">
                    Plain phrasing: {item.simplified_question_text}
                  </div>
                )}

                <div className="pt-2 border-t border-slate-200 dark:border-zinc-800 space-y-1">
                  <span className="text-xs font-bold uppercase opacity-60">Candidate Response:</span>
                  {item.candidate_answer ? (
                    <p className="text-sm text-slate-800 dark:text-zinc-200 whitespace-pre-wrap leading-relaxed bg-white dark:bg-zinc-900 p-3.5 rounded-xl border border-slate-200 dark:border-zinc-800">
                      {item.candidate_answer}
                    </p>
                  ) : (
                    <p className="text-xs text-amber-600 italic">No response submitted (skipped or ended early).</p>
                  )}
                </div>

                {item.evaluation && (
                  <div className="pt-2 border-t border-slate-200 dark:border-zinc-800 space-y-1.5 text-xs">
                    <div className="flex flex-wrap items-center gap-2 font-semibold">
                      <span className="text-indigo-700 dark:text-amber-300">
                        Evaluation Score: {item.evaluation.overall_turn_score ?? 'N/A'}/100
                      </span>
                      {item.evaluation.technical_accuracy_score != null && (
                        <span className="opacity-75">Technical: {item.evaluation.technical_accuracy_score}</span>
                      )}
                      {item.evaluation.relevance_score != null && (
                        <span className="opacity-75">Relevance: {item.evaluation.relevance_score}</span>
                      )}
                      {item.evaluation.depth_score != null && (
                        <span className="opacity-75">Depth: {item.evaluation.depth_score}</span>
                      )}
                    </div>
                    {item.evaluation.feedback_notes?.length > 0 && (
                      <ul className="list-disc list-inside opacity-80 space-y-0.5">
                        {item.evaluation.feedback_notes.map((note, idx) => (
                          <li key={idx}>{note}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </div>
            ))
          ) : (
            <p className="text-xs opacity-60">No transcript entries recorded.</p>
          )}
        </div>
      </div>

      {/* Phase 19: Historical Comparison */}
      {report.historical_comparison && (
        <div className="bg-white dark:bg-zinc-900 border border-slate-200 dark:border-amber-400/30 rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between border-b pb-3 border-slate-100 dark:border-zinc-800">
            <h2 className="text-xl font-bold">Historical Comparison (Same Job Profile)</h2>
            {!report.historical_comparison.insufficient_evidence && (
              <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 dark:bg-amber-400/20 dark:text-amber-300">
                Score Delta: {report.historical_comparison.score_delta >= 0 ? `+${report.historical_comparison.score_delta}` : report.historical_comparison.score_delta}
              </span>
            )}
          </div>

          {report.historical_comparison.insufficient_evidence ? (
            <p className="text-sm opacity-75">{report.historical_comparison.reason}</p>
          ) : (
            <div className="space-y-3 text-sm">
              <div className="flex flex-wrap gap-4 text-xs opacity-80">
                <span>Previous Score: <strong>{report.historical_comparison.previous_score}</strong> ({report.historical_comparison.previous_difficulty})</span>
                <span>Latest Score: <strong>{report.historical_comparison.latest_score}</strong> ({report.historical_comparison.latest_difficulty})</span>
                <span>Comparable Sessions: <strong>{report.historical_comparison.comparable_session_count}</strong></span>
              </div>
              {report.historical_comparison.fairness_note && (
                <p className="text-xs italic opacity-75">{report.historical_comparison.fairness_note}</p>
              )}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1 text-xs">
                {report.historical_comparison.improved_topics?.length > 0 && (
                  <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800">
                    <div className="font-bold mb-1">Improved Topics</div>
                    <div>{report.historical_comparison.improved_topics.join(', ')}</div>
                  </div>
                )}
                {report.historical_comparison.declined_topics?.length > 0 && (
                  <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800">
                    <div className="font-bold mb-1">Declined Topics</div>
                    <div>{report.historical_comparison.declined_topics.join(', ')}</div>
                  </div>
                )}
                {report.historical_comparison.new_strengths?.length > 0 && (
                  <div className="p-3 rounded-xl bg-indigo-50 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-800">
                    <div className="font-bold mb-1">New Strengths</div>
                    <div>{report.historical_comparison.new_strengths.join(', ')}</div>
                  </div>
                )}
                {report.historical_comparison.persistent_skill_gaps?.length > 0 && (
                  <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800">
                    <div className="font-bold mb-1">Persistent Skill Gaps</div>
                    <div>{report.historical_comparison.persistent_skill_gaps.join(', ')}</div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Agent 6: Interview Feedback */}
      <div className="bg-white dark:bg-zinc-900 border border-slate-200 dark:border-amber-400/40 rounded-2xl p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-indigo-600 dark:text-amber-400" />
            <span>Interview Feedback</span>
          </h2>
          {report.feedback?.overall_performance_level && (
            <span className="text-xs font-bold uppercase px-2.5 py-1 rounded-full bg-indigo-100 text-indigo-800 dark:bg-amber-900/40 dark:text-amber-300">
              {report.feedback.overall_performance_level.replace('_', ' ')}
            </span>
          )}
        </div>
        {report.feedback ? (
          <div className="space-y-3 text-sm">
            <p className="leading-relaxed opacity-90">{report.feedback.overall_feedback}</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              <div>
                <h3 className="text-xs font-bold uppercase opacity-70 mb-1">Key Strengths</h3>
                <ul className="list-disc list-inside text-xs space-y-1 opacity-85">
                  {(report.feedback.key_strengths || []).map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-xs font-bold uppercase opacity-70 mb-1">Areas for Improvement</h3>
                <ul className="list-disc list-inside text-xs space-y-1 opacity-85">
                  {(report.feedback.areas_for_improvement || []).map((a, i) => (
                    <li key={i}>{a}</li>
                  ))}
                </ul>
              </div>
            </div>
            {report.feedback.per_topic_performance?.length > 0 && (
              <div className="pt-2 border-t border-slate-200 dark:border-zinc-800">
                <h3 className="text-xs font-bold uppercase opacity-70 mb-2">Topic-Wise Performance</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                  {report.feedback.per_topic_performance.map((t, i) => (
                    <div key={i} className="p-2.5 rounded-lg bg-slate-50 dark:bg-zinc-950 border border-slate-200 dark:border-zinc-800">
                      <div className="font-semibold">{t.topic_name}</div>
                      <div className="opacity-75">
                        Answered: {t.questions_answered} | Avg Score: {t.average_score ?? 'N/A'}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <p className="text-xs opacity-60">Feedback is not yet available for this session.</p>
        )}
      </div>

      {/* Agent 7: Skill Gap & Learning Plan */}
      <div className="bg-white dark:bg-zinc-900 border border-slate-200 dark:border-amber-400/40 rounded-2xl p-6 shadow-sm space-y-4">
        <h2 className="text-lg font-bold">Skill Gap Analysis &amp; Learning Plan</h2>
        {report.skill_gap_plan ? (
          <div className="space-y-3 text-sm">
            <p className="leading-relaxed opacity-90">{report.skill_gap_plan.overall_assessment}</p>
            {report.skill_gap_plan.identified_gaps?.length > 0 ? (
              <div className="space-y-2.5">
                {report.skill_gap_plan.identified_gaps.map((gap, i) => (
                  <div key={i} className="p-3.5 rounded-xl bg-slate-50 dark:bg-zinc-950 border border-slate-200 dark:border-zinc-800 space-y-1 text-xs">
                    <div className="flex items-center justify-between font-bold">
                      <span>#{gap.priority_rank} {gap.skill_name} ({gap.related_topic})</span>
                      <span className="uppercase px-2 py-0.5 rounded bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">
                        {gap.severity}
                      </span>
                    </div>
                    <p className="opacity-85">{gap.explanation}</p>
                    <p className="font-semibold text-indigo-700 dark:text-amber-300">Goal: {gap.measurable_goal}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs opacity-75">No major skill gaps identified from evaluated responses.</p>
            )}
            {report.skill_gap_plan.learning_progression?.length > 0 && (
              <div>
                <h3 className="text-xs font-bold uppercase opacity-70 mb-1">Recommended Progression</h3>
                <ul className="list-disc list-inside text-xs space-y-1 opacity-85">
                  {report.skill_gap_plan.learning_progression.map((step, i) => (
                    <li key={i}>{step}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <p className="text-xs opacity-60">Skill-gap analysis is not yet available for this session.</p>
        )}
      </div>

      {/* Bottom Actions */}
      <div className="flex justify-between items-center pt-2">
        <Link
          to="/dashboard"
          className="px-5 py-2.5 rounded-xl border border-slate-300 dark:border-zinc-700 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-zinc-800 transition-colors"
        >
          Back to Dashboard
        </Link>
        <Link
          to="/setup"
          className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold rounded-xl shadow transition-colors dark:bg-amber-400 dark:text-black dark:hover:bg-amber-300"
        >
          Start Another Mock Interview
        </Link>
      </div>
    </div>
  );
}
