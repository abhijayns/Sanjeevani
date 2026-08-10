import React, { useState } from 'react';
import Header from './components/Header';
import Disclaimer from './components/Disclaimer';
import InputForm from './components/InputForm';
import ResultCard from './components/ResultCard';

function App() {
  const [view, setView] = useState('INPUT');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  
  const [formData, setFormData] = useState({
    text: '',
    language: 'English',
    reporter: 'Patient'
  });

  const handleAssess = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await fetch('/api/assess', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: formData.text,
          language: formData.language,
          reporter: formData.reporter
        }),
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Server error: ${response.status}`);
      }

      const data = await response.json();
      setResult(data);
      setView('RESULT');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (err) {
      console.error("Assessment failed:", err);
      setError(err.message || "Failed to connect to the triage service. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFormData({ text: '', language: 'English', reporter: 'Patient' });
    setResult(null);
    setError(null);
    setView('INPUT');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="min-h-screen flex flex-col">
      <Header />
      
      <main className="flex-1 w-full py-8 md:py-12 px-4">
        {/* Error Banner */}
        {error && view === 'INPUT' && (
          <div className="max-w-3xl mx-auto mb-6 animate-slide-down">
            <div className="bg-red-50 border border-red-200 rounded-2xl p-4 flex items-start gap-3">
              <div className="flex-shrink-0 w-8 h-8 bg-red-100 rounded-xl flex items-center justify-center">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <p className="text-sm font-semibold text-red-800">Connection Error</p>
                <p className="text-sm text-red-700 mt-0.5">{error}</p>
              </div>
              <button onClick={() => setError(null)} className="ml-auto text-red-400 hover:text-red-600">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>
        )}

        {view === 'INPUT' ? (
          <InputForm 
            formData={formData} 
            setFormData={setFormData} 
            onSubmit={handleAssess}
            loading={loading}
          />
        ) : (
          <ResultCard 
            result={result} 
            onReset={handleReset} 
            language={formData.language}
          />
        )}
      </main>

      <Disclaimer />
    </div>
  );
}

export default App;
