import React, { useEffect, useRef, useState } from 'react';

const InputForm = ({ formData, setFormData, onSubmit, loading }) => {
  const [draftText, setDraftText] = useState(formData.text || '');
  const [isListening, setIsListening] = useState(false);
  const [voiceError, setVoiceError] = useState('');
  const recognitionRef = useRef(null);
  const textareaRef = useRef(null);
  const placeholders = {
    'English': "Describe the symptoms...\ne.g., 'He has had fever for three days and difficulty breathing'",
    'Hindi': "लक्षण बताएं...\nजैसे, 'तीन दिन से बुखार है और सांस लेने में तकलीफ है'",
    'Kannada': "ಲಕ್ಷಣಗಳನ್ನು ವಿವರಿಸಿ...\nಉದಾ, 'ಮೂರು ದಿನಗಳಿಂದ ಜ್ವರ ಮತ್ತು ಉಸಿರಾಟದ ತೊಂದರೆ'"
  };

  const languages = [
    { key: 'English', label: 'English', flag: '🇬🇧' },
    { key: 'Hindi', label: 'हिंदी', flag: '🇮🇳' },
    { key: 'Kannada', label: 'ಕನ್ನಡ', flag: '🇮🇳' },
  ];

  const reporters = [
    { key: 'Patient', label: 'Patient', icon: '🧑', desc: 'I am the patient' },
    { key: 'Caregiver', label: 'Caregiver', icon: '👨‍👩‍👧', desc: 'Reporting for someone' },
    { key: 'ASHA Worker', label: 'ASHA Worker', icon: '👩‍⚕️', desc: 'Community health worker' },
  ];

  useEffect(() => {
    setDraftText(formData.text || '');
  }, [formData.text]);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setVoiceError('Voice input is not supported in this browser.');
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = formData.language === 'Hindi' ? 'hi-IN' : formData.language === 'Kannada' ? 'kn-IN' : 'en-US';
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0].transcript)
        .join(' ')
        .trim();

      if (transcript) {
        setFormData((prev) => ({
          ...prev,
          text: prev.text ? `${prev.text} ${transcript}`.trim() : transcript,
        }));
      }
      setVoiceError('');
    };

    recognition.onerror = (event) => {
      setIsListening(false);
      const message = event.error === 'not-allowed'
        ? 'Microphone access was denied.'
        : event.error === 'network'
          ? 'Speech service was unavailable. Please try again in Chrome or Edge with microphone access enabled.'
          : `Voice input failed: ${event.error}`;
      setVoiceError(message);
    };

    recognition.onstart = () => setIsListening(true);
    recognition.onend = () => setIsListening(false);
    recognitionRef.current = recognition;

    return () => recognition.stop();
  }, [formData.language, setFormData]);

  const handleTextChange = (e) => {
    const text = e.target.value;
    setDraftText(text);
    setFormData((prev) => ({ ...prev, text }));
  };

  const getCurrentText = () => {
    const textareaValue = textareaRef.current?.value ?? '';
    return (draftText || textareaValue).trim();
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = getCurrentText();
    if (trimmed) {
      const textToSubmit = trimmed;
      setDraftText(textToSubmit);
      setFormData((prev) => ({ ...prev, text: textToSubmit }));
      onSubmit();
    }
  };

  const handleVoiceToggle = async () => {
    if (!recognitionRef.current) {
      setVoiceError('Voice input is not supported in this browser.');
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
      return;
    }

    setVoiceError('');

    try {
      if (navigator.mediaDevices?.getUserMedia) {
        await navigator.mediaDevices.getUserMedia({ audio: true });
      }
      recognitionRef.current.start();
    } catch (error) {
      setIsListening(false);
      setVoiceError('Microphone access was denied or unavailable.');
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto animate-slide-up">
      <div className="glass-card rounded-3xl p-6 md:p-8 lg:p-10">
        
        {/* Section title */}
        <div className="mb-8">
          <h2 className="font-display text-2xl md:text-3xl font-bold text-slate-800 mb-2">
            Patient Assessment
          </h2>
          <p className="text-slate-500 text-sm">
            Describe the symptoms in your preferred language. We'll help determine how urgently care is needed.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-8 stagger">

          {/* ── Language Selection ── */}
          <div className="animate-fade-in">
            <label className="block text-sm font-semibold text-slate-700 mb-3">
              <span className="flex items-center gap-2">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-teal-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5h12M9 3v2m1.048 9.5A18.022 18.022 0 016.412 9m6.088 9h7M11 21l5-10 5 10M12.751 5C11.783 10.77 8.07 15.61 3 18.129" />
                </svg>
                Preferred Language
              </span>
            </label>
            <div className="flex flex-wrap gap-3">
              {languages.map(lang => (
                <button
                  key={lang.key}
                  type="button"
                  onClick={() => setFormData(prev => ({ ...prev, language: lang.key }))}
                  className={`group flex items-center gap-2.5 px-5 py-3 rounded-2xl text-sm font-medium transition-all duration-300 ${
                    formData.language === lang.key
                      ? 'bg-gradient-to-r from-teal-600 to-teal-500 text-white shadow-lg shadow-teal-500/25 scale-[1.02]'
                      : 'bg-white/80 text-slate-600 border border-slate-200 hover:border-teal-300 hover:bg-teal-50/50 hover:shadow-md'
                  }`}
                >
                  <span className="text-base">{lang.flag}</span>
                  {lang.label}
                </button>
              ))}
            </div>
          </div>

          {/* ── Reporter Selection ── */}
          <div className="animate-fade-in">
            <label className="block text-sm font-semibold text-slate-700 mb-3">
              <span className="flex items-center gap-2">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-teal-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                </svg>
                Who is reporting?
              </span>
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {reporters.map(rep => (
                <button
                  key={rep.key}
                  type="button"
                  onClick={() => setFormData(prev => ({ ...prev, reporter: rep.key }))}
                  className={`group flex flex-col items-center gap-1.5 p-4 rounded-2xl text-sm transition-all duration-300 ${
                    formData.reporter === rep.key
                      ? 'bg-teal-50 border-2 border-teal-500 text-teal-800 shadow-md shadow-teal-500/10'
                      : 'bg-white/80 border-2 border-transparent ring-1 ring-slate-200 text-slate-600 hover:ring-teal-300 hover:bg-teal-50/30'
                  }`}
                >
                  <span className="text-2xl">{rep.icon}</span>
                  <span className="font-semibold">{rep.label}</span>
                  <span className={`text-[11px] ${formData.reporter === rep.key ? 'text-teal-600' : 'text-slate-400'}`}>
                    {rep.desc}
                  </span>
                </button>
              ))}
            </div>
          </div>

          {/* ── Symptoms Input ── */}
          <div className="animate-fade-in">
            <label htmlFor="symptoms" className="block text-sm font-semibold text-slate-700 mb-3">
              <span className="flex items-center gap-2">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-teal-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                Symptoms Description
              </span>
            </label>
            <div className="relative">
              <textarea
                ref={textareaRef}
                id="symptoms"
                rows="5"
                value={draftText}
                onChange={handleTextChange}
                onInput={handleTextChange}
                placeholder={placeholders[formData.language] || placeholders['English']}
                className="w-full p-5 rounded-2xl border-2 border-slate-200 bg-white/90 focus:bg-white focus:ring-4 focus:ring-teal-500/10 focus:border-teal-500 transition-all duration-300 outline-none resize-none text-slate-800 placeholder-slate-400 text-base leading-relaxed shadow-inner"
                disabled={loading}
              />
              <div className="absolute bottom-3 right-3 flex items-center gap-2">
                {draftText.trim() && (
                  <div className="text-xs text-slate-400">
                    {draftText.trim().split(/\s+/).length} words
                  </div>
                )}
                <button
                  type="button"
                  onClick={handleVoiceToggle}
                  disabled={loading}
                  className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-all ${
                    isListening
                      ? 'bg-red-500 text-white shadow-lg shadow-red-500/20'
                      : 'bg-teal-50 text-teal-700 hover:bg-teal-100'
                  }`}
                >
                  {isListening ? '🎙 Listening...' : '🎤 Voice'}
                </button>
              </div>
            </div>
            {voiceError && <p className="mt-2 text-sm text-red-600">{voiceError}</p>}
            <p className="mt-2 text-xs text-slate-500">Tap Voice to speak your symptoms in English, Hindi, or Kannada.</p>
          </div>

          {/* ── Submit Button ── */}
          <div className="pt-2 animate-fade-in">
            <button
              type="submit"
              disabled={loading || !getCurrentText()}
              className="btn-glow w-full py-4 bg-gradient-to-r from-teal-600 via-teal-500 to-emerald-500 hover:from-teal-700 hover:via-teal-600 hover:to-emerald-600 disabled:from-slate-300 disabled:via-slate-300 disabled:to-slate-300 disabled:cursor-not-allowed text-white rounded-2xl font-semibold shadow-xl shadow-teal-500/25 hover:shadow-2xl hover:shadow-teal-500/30 transition-all duration-300 active:scale-[0.98] flex items-center justify-center gap-3 text-lg"
            >
              {loading ? (
                <>
                  <div className="relative w-5 h-5">
                    <div className="absolute inset-0 rounded-full border-2 border-white/30" />
                    <div className="absolute inset-0 rounded-full border-2 border-transparent border-t-white animate-spin" />
                  </div>
                  <span>Analyzing symptoms...</span>
                </>
              ) : (
                <>
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
                  </svg>
                  Assess Symptoms
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default InputForm;
