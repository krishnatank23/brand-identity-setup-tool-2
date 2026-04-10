import { useState, useEffect, useCallback } from 'react';
import AgentCard from '../components/AgentCard';
import LogoViewer from '../components/LogoViewer';
import ProgressTimeline from '../components/ProgressTimeline';
import { runNextStep, runFullWorkflow, getProject, regenerate } from '../services/api';

const AGENT_ORDER = [
  'idea_discovery', 'market_research', 'competitor_analysis', 'brand_strategy', 'naming',
  'visual_identity_agent', 'content_agent', 'guidelines_agent', 'export_agent',
];

const STEP_LABELS = {
  idea_discovery: { icon: '💡', label: 'Idea Analysis', color: 'from-blue-500 to-blue-600' },
  market_research: { icon: '📊', label: 'Market Research', color: 'from-purple-500 to-purple-600' },
  competitor_analysis: { icon: '🔍', label: 'Competitor Analysis', color: 'from-pink-500 to-pink-600' },
  brand_strategy: { icon: '🎯', label: 'Brand Strategy', color: 'from-red-500 to-red-600' },
  naming: { icon: '✏️', label: 'Brand Naming', color: 'from-orange-500 to-orange-600' },
  visual_identity_agent: { icon: '🎨', label: 'Visual Identity Direction', color: 'from-green-500 to-cyan-600' },
  content_agent: { icon: '📝', label: 'Content', color: 'from-teal-500 to-teal-600' },
  guidelines_agent: { icon: '📋', label: 'Guidelines', color: 'from-cyan-500 to-cyan-600' },
  export_agent: { icon: '📦', label: 'Export', color: 'from-indigo-500 to-indigo-600' },
};

export default function Dashboard({ project, onBack }) {
  const [agentOutputs, setAgentOutputs] = useState({});
  const [status, setStatus] = useState(project.status);
  const [loading, setLoading] = useState(false);
  const [runningAll, setRunningAll] = useState(false);
  const [error, setError] = useState('');
  const [expandedAgent, setExpandedAgent] = useState(null);
  const [activeAgentIndex, setActiveAgentIndex] = useState(0);
  const [autoFollowLatest, setAutoFollowLatest] = useState(true);

  const fetchState = useCallback(async () => {
    try {
      const res = await getProject(project.id);
      setAgentOutputs(res.data.agent_outputs || {});
      setStatus(res.data.project?.status || 'created');
    } catch (err) {
      console.error('Failed to fetch project state', err);
    }
  }, [project.id]);

  useEffect(() => {
    fetchState();
  }, [fetchState]);

  const completedAgents = AGENT_ORDER.filter((agentName) => agentOutputs[agentName]);

  useEffect(() => {
    if (!completedAgents.length) {
      setActiveAgentIndex(0);
      return;
    }

    setActiveAgentIndex((currentIndex) => {
      const maxIndex = completedAgents.length - 1;
      if (autoFollowLatest) return maxIndex;
      return Math.min(currentIndex, maxIndex);
    });
  }, [completedAgents.length, autoFollowLatest]);

  const handleNextStep = async () => {
    setLoading(true);
    setError('');
    setAutoFollowLatest(true);
    try {
      const res = await runNextStep(project.id);
      setStatus(res.data.status);
      await fetchState();
    } catch (err) {
      setError(err.response?.data?.detail || 'Step execution failed');
    } finally {
      setLoading(false);
    }
  };

  const handleRunAll = async () => {
    setRunningAll(true);
    setError('');
    setAutoFollowLatest(true);
    try {
      const res = await runFullWorkflow(project.id);
      setStatus(res.data.status);
      await fetchState();
    } catch (err) {
      setError(err.response?.data?.detail || 'Workflow failed');
    } finally {
      setRunningAll(false);
    }
  };

  const handleRegenerate = async (agentName, feedback = '') => {
    try {
      setError('');
      await regenerate(project.id, agentName, feedback);
      setAutoFollowLatest(false);
      await fetchState();
    } catch (err) {
      setError(err.response?.data?.detail || 'Regeneration failed');
    }
  };

  const progress = (completedAgents.length / AGENT_ORDER.length) * 100;
  const isComplete = status === 'completed';
  const activeAgentName = completedAgents[activeAgentIndex] || null;
  const activeOutput = activeAgentName ? agentOutputs[activeAgentName] : null;
  const activeStepIndex = activeAgentName ? AGENT_ORDER.indexOf(activeAgentName) + 1 : 0;

  const goPrevious = () => {
    setAutoFollowLatest(false);
    setActiveAgentIndex((index) => Math.max(index - 1, 0));
  };

  const goNext = () => {
    setAutoFollowLatest(false);
    setActiveAgentIndex((index) => Math.min(index + 1, Math.max(completedAgents.length - 1, 0)));
  };

  return (
    <div className="max-w-7xl mx-auto px-6 py-12 space-y-10 min-h-screen relative z-10">
      {/* Top Navigation & Status */}
      <div className="flex items-center justify-between animate-fade-in">
        <button 
          onClick={onBack} 
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-900/80 hover:bg-slate-800 border border-cyan-400/10 hover:border-cyan-400/25 text-white/80 hover:text-white transition-all"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
          Back to Home
        </button>
        <span className={`px-4 py-2 rounded-full font-semibold text-sm backdrop-blur ${
          isComplete 
            ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-400/30' 
            : status === 'running' 
            ? 'bg-amber-500/15 text-amber-300 border border-amber-400/30' 
            : 'bg-slate-800/70 text-white/60 border border-white/10'
        }`}>
          {status.charAt(0).toUpperCase() + status.slice(1)}
        </span>
      </div>

      {/* Project Info Card */}
      <div className="relative group animate-slide-up">
        <div className="absolute -inset-0.5 bg-gradient-to-r from-blue-700 via-cyan-500 to-indigo-700 rounded-2xl blur opacity-35 group-hover:opacity-55 transition duration-500" />
        <div className="relative bg-slate-950/90 backdrop-blur-xl rounded-2xl p-8 space-y-8 border border-cyan-500/10 shadow-2xl shadow-blue-950/40">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-400/20 text-cyan-200 text-[11px] uppercase tracking-[0.2em] font-bold mb-4">
              <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
              Workflow Viewer
            </div>
            <h1 className="text-3xl font-black bg-gradient-to-r from-cyan-300 via-blue-400 to-indigo-300 bg-clip-text text-transparent mb-3 uppercase tracking-tight">
              Brand Identity Project
            </h1>
            <p className="text-xl text-white/70 leading-relaxed font-medium">{project.idea}</p>
            <div className="flex items-center gap-4 mt-6 text-xs text-white/30">
              <span>ID: <span className="font-mono text-white/50">{project.id}</span></span>
              <span>•</span>
              <span>Created: {new Date(project.created_at).toLocaleString()}</span>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="space-y-4">
            <div className="flex justify-between items-end">
              <span className="text-sm font-bold text-white/50 uppercase tracking-widest">Pipeline Status</span>
              <span className="text-2xl font-black text-white">{Math.round(progress)}%</span>
            </div>
            <div className="relative h-4 bg-slate-800/80 rounded-full overflow-hidden border border-cyan-500/10 p-0.5">
              <div 
                className="h-full bg-gradient-to-r from-blue-600 via-cyan-400 to-indigo-400 rounded-full transition-all duration-1000 cubic-bezier(0.4, 0, 0.2, 1)" 
                style={{ width: `${progress}%` }} 
              />
            </div>
            <div className="flex justify-between text-[10px] text-white/40 font-mono uppercase tracking-widest">
              <span>Initialized</span>
              <span>{completedAgents.length} Agents Completed</span>
              <span>Brand Ready</span>
            </div>
          </div>

          {activeAgentName && (
            <div className="rounded-2xl border border-cyan-500/10 bg-slate-900/70 p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="text-[10px] font-black uppercase tracking-[0.22em] text-cyan-300/70 mb-2">Current Agent</div>
                <div className="text-2xl font-black text-white">{STEP_LABELS[activeAgentName]?.label || activeAgentName}</div>
                <div className="text-sm text-white/45 mt-1">
                  Page {activeAgentIndex + 1} of {completedAgents.length} • Step {activeStepIndex} of {AGENT_ORDER.length}
                </div>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={goPrevious}
                  disabled={activeAgentIndex <= 0}
                  className="px-4 py-2 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-white/70 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                >
                  ← Back
                </button>
                <button
                  onClick={goNext}
                  disabled={activeAgentIndex >= completedAgents.length - 1}
                  className="px-4 py-2 rounded-xl bg-blue-600/20 hover:bg-blue-500/20 border border-cyan-400/20 text-cyan-200 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                >
                  Next →
                </button>
              </div>
            </div>
          )}

          {/* Controls */}
          {!isComplete && (
            <div className="flex flex-wrap gap-4 pt-4 border-t border-white/5">
              <button 
                onClick={handleNextStep} 
                disabled={loading || runningAll} 
                className="flex-1 min-w-[180px] flex items-center justify-center gap-3 px-8 py-4 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 hover:from-blue-500 hover:to-cyan-400 text-white font-bold transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-blue-500/20 active:scale-95"
              >
                {loading ? (
                  <>
                    <div className="w-5 h-5 border-3 border-white/30 border-t-white rounded-full animate-spin" />
                    <span>Executing...</span>
                  </>
                ) : (
                  <>
                    <span className="text-xl">▶</span>
                    <span>NEXT STEP</span>
                  </>
                )}
              </button>
              <button 
                onClick={handleRunAll} 
                disabled={loading || runningAll} 
                className="flex-1 min-w-[180px] flex items-center justify-center gap-3 px-8 py-4 rounded-xl bg-slate-900/80 hover:bg-slate-800 border border-cyan-500/10 hover:border-cyan-400/20 text-white font-bold transition-all disabled:opacity-50 disabled:cursor-not-allowed active:scale-95"
              >
                {runningAll ? (
                  <>
                    <div className="w-5 h-5 border-3 border-white/30 border-t-white rounded-full animate-spin" />
                    <span>Processing All...</span>
                  </>
                ) : (
                  <>
                    <span className="text-xl">⚡</span>
                    <span>RUN FULL PIPELINE</span>
                  </>
                )}
              </button>
            </div>
          )}

          {isComplete && (
            <div className="p-6 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center gap-5 animate-fade-in-up">
              <div className="w-12 h-12 rounded-full bg-emerald-500/20 flex items-center justify-center text-2xl">✅</div>
              <div>
                <h4 className="font-black text-emerald-400 uppercase tracking-tight">Generation Successful</h4>
                <p className="text-sm text-emerald-300/70">Your complete brand ecosystem is now persistent and ready for deployment.</p>
              </div>
            </div>
          )}

          {error && (
            <div className="p-6 rounded-xl bg-red-500/10 border border-red-500/20 flex items-start gap-4 animate-shake">
              <span className="text-2xl mt-1">⚠️</span>
              <div>
                <h4 className="font-bold text-red-400 uppercase tracking-tight text-sm">System Error</h4>
                <p className="text-sm text-red-300/70">{error}</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Progress Timeline View */}
      <div className="space-y-8">
        <div className="flex items-center gap-4">
          <h2 className="text-2xl font-black text-white uppercase tracking-tighter">Workflow Pipeline</h2>
          <div className="h-px flex-1 bg-white/5" />
        </div>
        <ProgressTimeline 
          agents={AGENT_ORDER} 
          labels={STEP_LABELS} 
          completed={completedAgents} 
          expandedAgent={expandedAgent || activeAgentName} 
          onExpandAgent={(agentName) => {
            setAutoFollowLatest(false);
            setExpandedAgent(agentName);
            const nextIndex = completedAgents.indexOf(agentName);
            if (nextIndex >= 0) {
              setActiveAgentIndex(nextIndex);
            }
          }} 
        />
      </div>

      {/* Agent Output Grid */}
      <div className="space-y-8">
        <div className="flex items-center gap-4">
          <h2 className="text-2xl font-black text-white uppercase tracking-tighter">Identity Generation</h2>
          <div className="h-px flex-1 bg-white/5" />
        </div>
        
        {completedAgents.length === 0 ? (
          <div className="text-center py-24 rounded-3xl bg-white/2 border border-dashed border-white/10 animate-pulse-slow">
            <div className="text-6xl mb-6">🛰️</div>
            <h3 className="text-xl font-bold text-white/60 mb-2 uppercase">Awaiting Activation</h3>
            <p className="text-white/30 max-w-sm mx-auto text-sm">Initialize the pipeline to start receiving neural outputs from the agent swarm.</p>
          </div>
        ) : (
          <div className="grid gap-8">
            {activeAgentName && activeOutput ? (
              <div className="space-y-6 animate-slide-up">
                <div className="flex items-center justify-between gap-4 rounded-2xl border border-cyan-500/10 bg-slate-900/70 px-5 py-4">
                  <div>
                    <div className="text-[10px] font-black uppercase tracking-[0.22em] text-cyan-300/70">Viewing</div>
                    <div className="text-lg font-bold text-white">{STEP_LABELS[activeAgentName]?.label || activeAgentName}</div>
                  </div>
                  <div className="text-sm text-white/45">
                    Output {activeAgentIndex + 1} / {completedAgents.length}
                  </div>
                </div>

                {activeAgentName === 'visual_identity_agent' && activeOutput.output_json ? (
                  <>
                    <div className="animate-fade-in">
                      <LogoViewer logoData={activeOutput.output_json} onRegenerate={handleRegenerate} />
                    </div>

                    <AgentCard
                      agentName={activeAgentName}
                      output={activeOutput}
                      onRegenerate={handleRegenerate}
                      isExpanded={true}
                      onToggle={() => {}}
                    />
                  </>
                ) : (
                  <AgentCard 
                    agentName={activeAgentName} 
                    output={activeOutput} 
                    onRegenerate={handleRegenerate}
                    isExpanded={expandedAgent === activeAgentName}
                    onToggle={() => setExpandedAgent(expandedAgent === activeAgentName ? null : activeAgentName)}
                  />
                )}

                <div className="flex flex-wrap gap-3 justify-between pt-2">
                  <button
                    onClick={goPrevious}
                    disabled={activeAgentIndex <= 0}
                    className="px-5 py-3 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-white/80 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                  >
                    ← Previous Page
                  </button>
                  <button
                    onClick={goNext}
                    disabled={activeAgentIndex >= completedAgents.length - 1}
                    className="px-5 py-3 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 hover:from-blue-500 hover:to-cyan-400 text-white font-semibold disabled:opacity-40 disabled:cursor-not-allowed transition-all"
                  >
                    Next Page →
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        )}
      </div>

      {/* Final Export View */}
      {isComplete && agentOutputs.export_agent && (
        <div className="relative group py-12 pt-0">
          <div className="absolute -inset-1 bg-gradient-to-r from-emerald-500 via-cyan-500 to-blue-500 rounded-3xl blur opacity-25 group-hover:opacity-40 transition duration-500" />
          <div className="relative bg-slate-950 rounded-3xl p-12 text-center space-y-8 border border-white/10">
            <div className="flex justify-center">
              <div className="w-24 h-24 rounded-full bg-emerald-500/10 flex items-center justify-center text-5xl animate-bounce">📦</div>
            </div>
            <div>
              <h2 className="text-4xl font-black text-white uppercase tracking-tighter">Brand Distribution Ready</h2>
              <p className="text-white/50 max-w-2xl mx-auto mt-4 leading-relaxed">
                Your brand architecture has been fully compiled into high-fidelity documents. 
                Download your comprehensive brand kit across multiple formats.
              </p>
            </div>
            
            <div className="flex justify-center gap-4 flex-wrap pt-4">
              {agentOutputs.export_agent?.output_json?.pdf_path && (
                <a 
                  href={`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}${agentOutputs.export_agent.output_json.pdf_download_url || `/exports/${agentOutputs.export_agent.output_json.pdf_path.split('/').pop()}`}`} 
                  target="_blank" 
                  rel="noopener noreferrer" 
                  className="group flex items-center gap-4 px-10 py-5 rounded-2xl bg-white text-slate-950 font-black transition-all hover:scale-105 active:scale-95 shadow-xl shadow-white/10"
                >
                  <span className="text-2xl">📄</span>
                  <div className="text-left">
                    <div className="text-[10px] uppercase opacity-50 tracking-widest">Format</div>
                    <div>DOWNLOAD PDF</div>
                  </div>
                </a>
              )}
              {agentOutputs.export_agent?.output_json?.docx_path && (
                <a 
                  href={`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}${agentOutputs.export_agent.output_json.docx_download_url || `/exports/${agentOutputs.export_agent.output_json.docx_path.split('/').pop()}`}`} 
                  target="_blank" 
                  rel="noopener noreferrer" 
                  className="group flex items-center gap-4 px-10 py-5 rounded-2xl bg-white/5 hover:bg-white/10 border border-white/20 text-white font-black transition-all hover:scale-105 active:scale-95"
                >
                  <span className="text-2xl">📝</span>
                  <div className="text-left">
                    <div className="text-[10px] uppercase opacity-50 tracking-widest">Format</div>
                    <div>DOWNLOAD DOCX</div>
                  </div>
                </a>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
