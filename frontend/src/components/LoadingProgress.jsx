import React, { useEffect, useState } from 'react';

const STAGES = [
  { id: 1, title: "Parsing Input & Extracting Claims", desc: "Isolating individual verifiable factual assertions..." },
  { id: 2, title: "Retrieving Web Evidence & Counter-Evidence", desc: "Querying Tavily indices with dual supporting and refutation angles..." },
  { id: 3, title: "Cross-Examining Sources with Claude AI", desc: "Synthesizing multi-source passages and testing claim consistency..." },
  { id: 4, title: "Auditing Citations & Rejecting Hallucinations", desc: "Verifying exact source passage identifiers and computing confidence..." },
];

export default function LoadingProgress() {
  const [currentStep, setCurrentStep] = useState(1);

  useEffect(() => {
    const timer1 = setTimeout(() => setCurrentStep(2), 1800);
    const timer2 = setTimeout(() => setCurrentStep(3), 4200);
    const timer3 = setTimeout(() => setCurrentStep(4), 7000);

    return () => {
      clearTimeout(timer1);
      clearTimeout(timer2);
      clearTimeout(timer3);
    };
  }, []);

  return (
    <div className="card loading-card" aria-live="polite">
      <div className="loading-header">
        <div className="pulsing-spinner"></div>
        <div>
          <h3 className="loading-title">Conducting Investigative Evidence Synthesis</h3>
          <p className="loading-subtitle">
            Evidence AI retrieves live web sources and cross-examines evidence rather than generating ungrounded assertions.
          </p>
        </div>
      </div>

      <div className="stepper-container">
        {STAGES.map((stage) => {
          const isDone = currentStep > stage.id;
          const isCurrent = currentStep === stage.id;

          return (
            <div
              key={stage.id}
              className={`stepper-item ${isDone ? 'done' : ''} ${isCurrent ? 'current' : ''}`}
            >
              <div className="stepper-badge">
                {isDone ? (
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" className="step-check">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                ) : (
                  <span>{stage.id}</span>
                )}
              </div>
              <div className="stepper-content">
                <span className="stepper-title">{stage.title}</span>
                <span className="stepper-desc">{stage.desc}</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
