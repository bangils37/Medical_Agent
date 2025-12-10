import React from 'react'
import { motion } from 'framer-motion'
import { Circle, ArrowRight, Activity } from 'lucide-react'

const LangGraphVisualizer = ({ nodes, edges, activeNode }) => {
  return (
    <div className="p-4 bg-slate-900 rounded-3xl border border-white/10 shadow-2xl overflow-hidden relative min-h-[300px] flex flex-col">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-2">
          <Activity size={16} className="text-blue-400" />
          <span className="text-[10px] font-black text-white uppercase tracking-widest">LangGraph Real-time Engine</span>
        </div>
        <div className="flex gap-1">
          <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse" />
          <div className="w-2 h-2 bg-slate-700 rounded-full" />
          <div className="w-2 h-2 bg-slate-700 rounded-full" />
        </div>
      </div>

      <div className="flex-1 flex flex-col items-center justify-center gap-8 relative">
        {nodes.map((node, i) => (
          <React.Fragment key={node.id}>
            <motion.div 
              animate={{ 
                scale: activeNode === node.id ? 1.1 : 1,
                borderColor: activeNode === node.id ? 'rgb(59, 130, 246)' : 'rgb(51, 65, 85)'
              }}
              className={`px-4 py-2 rounded-xl border-2 flex items-center gap-2 transition-colors ${activeNode === node.id ? 'bg-blue-600/20 text-white' : 'bg-slate-800/40 text-slate-400'}`}
            >
              <Circle size={12} fill={activeNode === node.id ? 'currentColor' : 'transparent'} />
              <span className="text-[10px] font-bold uppercase tracking-tight">{node.label}</span>
            </motion.div>
            
            {i < nodes.length - 1 && (
              <motion.div 
                animate={{ 
                  color: activeNode === node.id ? 'rgb(59, 130, 246)' : 'rgb(71, 85, 105)'
                }}
                className="flex flex-col items-center"
              >
                <ArrowRight size={16} className="rotate-90" />
              </motion.div>
            )}
          </React.Fragment>
        ))}
      </div>

      <div className="mt-6 pt-4 border-t border-white/5 flex items-center justify-between">
        <p className="text-[9px] text-slate-500 font-medium italic">Latency: 240ms</p>
        <p className="text-[9px] text-slate-500 font-medium">Session: 0x4f...a2</p>
      </div>
    </div>
  )
}

export default LangGraphVisualizer
