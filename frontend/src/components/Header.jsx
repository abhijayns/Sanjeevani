import React from 'react';

const Header = () => {
  return (
    <header className="w-full relative overflow-hidden">
      {/* Gradient background */}
      <div className="absolute inset-0 bg-gradient-to-br from-teal-800 via-teal-700 to-emerald-600" />
      
      {/* Decorative pattern overlay */}
      <div className="absolute inset-0 opacity-10" style={{
        backgroundImage: `radial-gradient(circle at 25% 50%, white 1px, transparent 1px),
                          radial-gradient(circle at 75% 50%, white 1px, transparent 1px)`,
        backgroundSize: '40px 40px'
      }} />
      
      {/* Glow effect */}
      <div className="absolute -top-20 -right-20 w-60 h-60 bg-teal-400/20 rounded-full blur-3xl" />
      <div className="absolute -bottom-10 -left-10 w-40 h-40 bg-emerald-400/20 rounded-full blur-3xl" />

      <div className="relative max-w-5xl mx-auto px-5 py-6 flex items-center justify-between">
        <div className="flex items-center gap-4">
          {/* Icon */}
          <div className="relative">
            <div className="bg-white/15 backdrop-blur-sm p-3 rounded-2xl border border-white/20 shadow-lg shadow-teal-900/20">
              <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" className="w-7 h-7 text-white animate-float">
                <path d="M11.645 20.91l-.007-.003-.022-.012a15.247 15.247 0 01-.383-.218 25.18 25.18 0 01-4.244-3.17C4.688 15.36 2.25 12.174 2.25 8.25 2.25 5.322 4.714 3 7.688 3A5.5 5.5 0 0112 5.052 5.5 5.5 0 0116.313 3c2.973 0 5.437 2.322 5.437 5.25 0 3.925-2.438 7.111-4.739 9.256a25.175 25.175 0 01-4.244 3.17 15.247 15.247 0 01-.383.219l-.022.012-.007.004-.003.001a.752.752 0 01-.704 0l-.003-.001z" />
                <path fillRule="evenodd" d="M12 7.5a.75.75 0 01.75.75v2.25h2.25a.75.75 0 010 1.5h-2.25v2.25a.75.75 0 01-1.5 0v-2.25H9a.75.75 0 010-1.5h2.25V8.25A.75.75 0 0112 7.5z" clipRule="evenodd" fill="rgba(255,255,255,0.9)" />
              </svg>
            </div>
          </div>

          {/* Text */}
          <div>
            <h1 className="font-display text-2xl md:text-3xl font-bold text-white tracking-tight">
              Sanjeevani
            </h1>
            <p className="text-teal-200/80 text-xs md:text-sm font-medium tracking-wide mt-0.5">
              Multilingual Health Triage Assistant
            </p>
          </div>
        </div>

        {/* Powered by badge */}
        <div className="hidden sm:flex items-center gap-2 bg-white/10 backdrop-blur-sm px-3 py-1.5 rounded-full border border-white/15">
          <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          <span className="text-xs text-teal-100 font-medium">Powered by Gemma 4</span>
        </div>
      </div>
    </header>
  );
};

export default Header;
