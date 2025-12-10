import React from 'react'
import { ChevronRight, Home, Activity, FileText, Zap } from 'lucide-react'

const Breadcrumbs = ({ steps }) => {
  return (
    <nav className="flex items-center space-x-2 text-[10px] font-black uppercase tracking-widest text-slate-400 overflow-x-auto whitespace-nowrap scrollbar-hide py-2 px-4 bg-slate-50 border-b border-slate-100">
      <div className="flex items-center hover:text-blue-600 cursor-pointer transition-colors">
        <Home size={12} className="mr-1" />
        <span>Root</span>
      </div>
      
      {steps.map((step, index) => (
        <React.Fragment key={index}>
          <ChevronRight size={10} className="text-slate-300" />
          <div className={`flex items-center gap-1.5 px-2 py-1 rounded-md transition-all ${step.active ? 'bg-blue-50 text-blue-600' : 'hover:text-slate-600 cursor-pointer'}`}>
            {step.type === 'action' && <Zap size={10} />}
            {step.type === 'process' && <Activity size={10} />}
            {step.type === 'result' && <FileText size={10} />}
            <span>{step.label}</span>
          </div>
        </React.Fragment>
      ))}
    </nav>
  )
}

export default Breadcrumbs
