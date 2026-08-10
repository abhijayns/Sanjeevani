import React, { useEffect, useRef, useState } from 'react';

const ResultCard = ({ result, onReset, language = 'English' }) => {
  const [showExtracted, setShowExtracted] = useState(false);
  const hasAutoSpokenRef = useRef(false);

  if (!result) return null;

  const getUrgencyConfig = (urgency) => {
    switch (urgency) {
      case 'EMERGENCY':
        return {
          gradient: 'from-red-600 via-red-500 to-rose-500',
          lightBg: 'bg-red-50',
          border: 'border-red-200',
          badge: 'bg-red-100 text-red-700 border-red-200',
          text: 'text-red-900',
          icon: '🚨',
          label: 'EMERGENCY CARE NEEDED',
          sublabel: 'Seek immediate medical attention',
          animation: 'animate-pulse-emergency',
          glow: 'shadow-red-500/30',
        };
      case 'VISIT_PROVIDER':
        return {
          gradient: 'from-amber-500 via-orange-500 to-amber-500',
          lightBg: 'bg-amber-50',
          border: 'border-amber-200',
          badge: 'bg-amber-100 text-amber-700 border-amber-200',
          text: 'text-amber-900',
          icon: '⚠️',
          label: 'VISIT HEALTHCARE PROVIDER',
          sublabel: 'Medical consultation recommended today',
          animation: '',
          glow: 'shadow-amber-500/20',
        };
      case 'HOME_CARE':
        return {
          gradient: 'from-emerald-500 via-green-500 to-emerald-500',
          lightBg: 'bg-emerald-50',
          border: 'border-emerald-200',
          badge: 'bg-emerald-100 text-emerald-700 border-emerald-200',
          text: 'text-emerald-900',
          icon: '✅',
          label: 'HOME CARE APPROPRIATE',
          sublabel: 'Monitor symptoms and rest at home',
          animation: '',
          glow: 'shadow-emerald-500/20',
        };
      default:
        return {
          gradient: 'from-slate-500 to-slate-400',
          lightBg: 'bg-slate-50',
          border: 'border-slate-200',
          badge: 'bg-slate-100 text-slate-700 border-slate-200',
          text: 'text-slate-900',
          icon: 'ℹ️',
          label: 'ASSESSMENT COMPLETE',
          sublabel: '',
          animation: '',
          glow: 'shadow-slate-500/10',
        };
    }
  };

  const config = getUrgencyConfig(result.urgency);

  const speakResult = () => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;

    const languageMap = {
      English: 'en-US',
      Hindi: 'hi-IN',
      Kannada: 'kn-IN',
    };

    const textToSpeak = [
      result.explanation,
      result.next_steps?.join(' '),
      `Urgency: ${result.urgency}`,
    ].filter(Boolean).join('. ');

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(textToSpeak);
    utterance.lang = languageMap[language] || 'en-US';
    utterance.rate = 1;
    utterance.pitch = 1;
    window.speechSynthesis.speak(utterance);
  };

  useEffect(() => {
    if (!result) {
      hasAutoSpokenRef.current = false;
      return;
    }

    if (!hasAutoSpokenRef.current) {
      hasAutoSpokenRef.current = true;
      speakResult();
    }
  }, [result, language]);

  return (
    <div className="w-full max-w-3xl mx-auto animate-scale-in">
      <div className={`glass-card rounded-3xl overflow-hidden shadow-2xl ${config.glow} transition-all`}>
        
        {/* ── Urgency Header ── */}
        <div className={`relative bg-gradient-to-r ${config.gradient} p-8 md:p-10 ${config.animation}`}>
          {/* Decorative circles */}
          <div className="absolute top-0 right-0 w-32 h-32 bg-white/10 rounded-full -translate-y-1/2 translate-x-1/3" />
          <div className="absolute bottom-0 left-8 w-16 h-16 bg-white/10 rounded-full translate-y-1/2" />
          
          <div className="relative flex flex-col items-center text-center">
            <div className="text-5xl mb-3">{config.icon}</div>
            <h2 className="font-display text-2xl md:text-3xl font-bold text-white tracking-wide mb-1">
              {config.label}
            </h2>
            {config.sublabel && (
              <p className="text-white/80 text-sm font-medium">{config.sublabel}</p>
            )}
            <button
              type="button"
              onClick={speakResult}
              className="mt-4 rounded-full bg-white/20 px-4 py-2 text-sm font-semibold text-white backdrop-blur hover:bg-white/30"
            >
              🔊 Read aloud
            </button>
          </div>
        </div>

        <div className="p-6 md:p-8 lg:p-10 space-y-8 stagger">
          
          {/* ── Safety Override Warning ── */}
          {result.safety_override && (
            <div className="bg-red-50 border border-red-200 p-5 rounded-2xl animate-slide-down">
              <div className="flex gap-3">
                <div className="flex-shrink-0 w-10 h-10 bg-red-100 rounded-xl flex items-center justify-center">
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z" />
                  </svg>
                </div>
                <div>
                  <h3 className="text-sm font-bold text-red-800">Safety Layer Override Active</h3>
                  <p className="mt-1 text-sm text-red-700">
                    The deterministic safety engine detected emergency symptoms and overrode the AI assessment.
                  </p>
                  {result.triggered_rules?.length > 0 && (
                    <ul className="mt-2 space-y-1">
                      {result.triggered_rules.map((rule, i) => (
                        <li key={i} className="text-xs text-red-600 flex items-center gap-1.5">
                          <span className="w-1 h-1 rounded-full bg-red-400" />
                          Detected: <strong>{rule.symptom}</strong>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* ── Protocols Consulted ── */}
          {result.protocols_used?.length > 0 && (
            <div className="animate-fade-in">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Protocols Consulted</h3>
              <div className="flex flex-wrap gap-2">
                {result.protocols_used.map((protocol, i) => (
                  <span key={i} className="inline-flex items-center gap-1.5 bg-teal-50 text-teal-700 px-3.5 py-2 rounded-xl text-xs font-semibold border border-teal-100 shadow-sm">
                    <svg xmlns="http://www.w3.org/2000/svg" className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    {protocol}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* ── Explainable Triage ── */}
          {result.explanation_breakdown && (
            <div className="animate-fade-in">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Explainable Triage</h3>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="bg-white/80 p-4 rounded-2xl border border-slate-200 shadow-sm">
                  <p className="text-xs uppercase tracking-[0.16em] text-slate-400 mb-2">Detected Symptoms</p>
                  <p className="text-sm text-slate-700">{result.explanation_breakdown.detected_symptoms.join(', ') || 'None'}</p>
                </div>
                <div className="bg-white/80 p-4 rounded-2xl border border-slate-200 shadow-sm">
                  <p className="text-xs uppercase tracking-[0.16em] text-slate-400 mb-2">Relevant Red Flags</p>
                  <p className="text-sm text-slate-700">{result.explanation_breakdown.red_flags.join(', ') || 'None'}</p>
                </div>
                <div className="bg-white/80 p-4 rounded-2xl border border-slate-200 shadow-sm md:col-span-2">
                  <p className="text-xs uppercase tracking-[0.16em] text-slate-400 mb-2">Provider-facing Reasoning</p>
                  <p className="text-sm text-slate-700">{result.explanation_breakdown.reasoning || 'No explanation available.'}</p>
                </div>
              </div>
            </div>
          )}

          {/* ── Explanation ── */}
          <div className="animate-fade-in">
            <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Assessment</h3>
            <div className="bg-white/70 p-5 md:p-6 rounded-2xl border border-slate-100 shadow-sm">
              <p className="text-slate-700 leading-relaxed text-base md:text-lg">
                {result.explanation}
              </p>
            </div>
          </div>

          {/* ── Next Steps ── */}
          <div className="animate-fade-in">
            <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Recommended Actions</h3>
            <div className="space-y-3">
              {result.next_steps?.map((step, index) => (
                <div key={index} className="flex items-start gap-4 bg-white/70 p-4 rounded-2xl border border-slate-100 shadow-sm transition-all hover:shadow-md">
                  <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-teal-500 to-emerald-500 text-white flex items-center justify-center flex-shrink-0 text-sm font-bold shadow-md shadow-teal-500/20">
                    {index + 1}
                  </div>
                  <span className="text-slate-700 leading-relaxed pt-1">{step}</span>
                </div>
              ))}
            </div>
          </div>

          {/* ── Function Executed ── */}
          <div className="animate-fade-in">
            <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Action Taken</h3>
            <div className={`p-4 rounded-2xl border ${config.border} ${config.lightBg}`}>
              <div className="flex items-center gap-3">
                <div className={`w-8 h-8 rounded-xl flex items-center justify-center text-sm ${config.badge}`}>
                  {result.urgency === 'EMERGENCY' ? '🚑' : result.urgency === 'VISIT_PROVIDER' ? '🏥' : '🏠'}
                </div>
                <div>
                  <p className={`text-sm font-semibold ${config.text}`}>
                    {result.function_executed?.action || 'Action logged'}
                  </p>
                  {result.function_executed?.message && (
                    <p className="text-xs text-slate-500 mt-0.5">{result.function_executed.message}</p>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* ── Local Resource Guidance ── */}
          {result.resource_suggestion && Object.keys(result.resource_suggestion).length > 0 && (
            <div className="animate-fade-in">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Local Resource Guidance</h3>
              <div className="p-5 rounded-3xl border border-slate-200 bg-slate-50 shadow-sm space-y-4">
                <div className="text-sm text-slate-700">
                  <span className="font-semibold">Recommended contact:</span> {result.resource_suggestion.contact_number}
                </div>
                <div className="text-sm text-slate-700">
                  <span className="font-semibold">Suggested facility:</span> {result.resource_suggestion.facility}
                </div>
                <div className="text-sm text-slate-700">
                  <span className="font-semibold">Support note:</span> {result.resource_suggestion.support_note}
                </div>
                {result.resource_suggestion.follow_up && (
                  <div className="text-sm text-slate-700">
                    <span className="font-semibold">Follow-up:</span> {result.resource_suggestion.follow_up}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ── Follow-up Monitoring ── */}
          {result.follow_up_plan && (
            <div className="animate-fade-in">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Follow-up Monitoring</h3>
              <div className="p-5 rounded-3xl border border-slate-200 bg-slate-50 shadow-sm space-y-4">
                {result.follow_up_plan.reassess_in_hours && (
                  <div className="text-sm text-slate-700">
                    <span className="font-semibold">Reassess after:</span> {result.follow_up_plan.reassess_in_hours} hours
                  </div>
                )}
                {result.follow_up_plan.reassess_if && (
                  <div className="text-sm text-slate-700">
                    <span className="font-semibold">Reassess if:</span> {result.follow_up_plan.reassess_if}
                  </div>
                )}
                <div className="text-sm text-slate-700">
                  <span className="font-semibold">Follow-up message:</span> {result.follow_up_plan.message}
                </div>
                <div className="text-sm text-slate-700">
                  <span className="font-semibold">Watch for:</span> {result.follow_up_plan.watch_for?.join(', ')}</div>
              </div>
            </div>
          )}

          {/* ── Technical Details (Collapsible) ── */}
          <div className="border border-slate-200 rounded-2xl overflow-hidden bg-white/40 animate-fade-in">
            <button 
              onClick={() => setShowExtracted(!showExtracted)}
              className="w-full px-5 py-4 flex items-center justify-between hover:bg-slate-50/80 transition-colors"
            >
              <span className="flex items-center gap-2 text-sm font-semibold text-slate-600">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
                </svg>
                Technical Details
              </span>
              <svg 
                xmlns="http://www.w3.org/2000/svg" 
                className={`h-4 w-4 text-slate-400 transition-transform duration-300 ${showExtracted ? 'rotate-180' : ''}`}
                fill="none" viewBox="0 0 24 24" stroke="currentColor"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>
            
            {showExtracted && (
              <div className="px-5 pb-5 border-t border-slate-100 space-y-5 animate-slide-down">
                
                {/* Function */}
                <div className="pt-4">
                  <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Function Called</span>
                  <div className="mt-2">
                    <code className="inline-block bg-slate-800 text-emerald-400 px-3 py-1.5 rounded-lg text-xs font-mono">
                      {result.function_executed?.function || 'N/A'}()
                    </code>
                  </div>
                </div>

                {/* Extracted */}
                {result.extracted_symptoms && Object.keys(result.extracted_symptoms).length > 0 && (
                  <div>
                    <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">AI Extraction</span>
                    <pre className="mt-2 bg-slate-900 text-slate-200 p-4 rounded-xl overflow-x-auto text-xs font-mono leading-relaxed">
                      {JSON.stringify(result.extracted_symptoms, null, 2)}
                    </pre>
                  </div>
                )}

                {/* Reasoning */}
                {result.reasoning && (
                  <div>
                    <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Triage Reasoning</span>
                    <p className="mt-2 text-sm text-slate-600 italic border-l-3 border-teal-300 pl-4 py-1">
                      {result.reasoning}
                    </p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* ── New Assessment Button ── */}
          <div className="pt-2 flex justify-center animate-fade-in">
            <button
              onClick={onReset}
              className="group flex items-center gap-2.5 px-8 py-3.5 bg-white border-2 border-teal-500 text-teal-700 hover:bg-teal-500 hover:text-white rounded-2xl font-semibold shadow-md transition-all duration-300 active:scale-[0.98]"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 transition-transform group-hover:-rotate-45" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              Start New Assessment
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ResultCard;
