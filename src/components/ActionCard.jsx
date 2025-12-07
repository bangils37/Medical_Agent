import React from 'react'

const ActionCard = ({ icon: Icon, title, description, colorClass }) => {
  return (
    <div className={`p-6 bg-white border border-slate-100 rounded-3xl shadow-sm cursor-pointer transition-all ${colorClass}`}>
      <div className="w-12 h-12 bg-slate-50 rounded-2xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
        <Icon size={24} className="text-slate-600" />
      </div>
      <h3 className="text-lg font-black text-slate-800 mb-2">{title}</h3>
      <p className="text-xs text-slate-500 leading-relaxed">{description}</p>
    </div>
  )
}

export default ActionCard
