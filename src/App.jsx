import React, { useState } from 'react'

function App() {
  const [isSidebarOpen, setSidebarOpen] = useState(true)

  return (
    <div className="flex h-screen bg-slate-50 font-sans circuit-bg">
      {/* Sidebar Overlay */}
      {!isSidebarOpen && (
        <div 
          className="fixed inset-0 bg-slate-900/20 backdrop-blur-sm z-30 lg:hidden"
          onClick={() => setSidebarOpen(true)}
        ></div>
      )}

      {/* Sidebar */}
      <nav className={`fixed inset-y-0 left-0 z-40 w-80 dark-sidebar flex flex-col p-6 transition-transform duration-300 lg:relative lg:translate-x-0 ${isSidebarOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <h1 className="text-xl font-bold mb-8">MeAg</h1>
        <div className="flex-1 space-y-4">
          <div className="p-3 bg-white/10 rounded-lg">New Chat</div>
          <div className="p-3 hover:bg-white/5 rounded-lg cursor-pointer">History</div>
        </div>
        <div className="mt-auto p-4 border-t border-white/10">
          User Profile
        </div>
      </nav>

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b bg-white/60 backdrop-blur-xl flex items-center px-4 lg:px-8 justify-between z-20">
          <div className="flex items-center gap-4">
            <button 
              onClick={() => setSidebarOpen(!isSidebarOpen)}
              className="p-2 hover:bg-slate-100 rounded-xl lg:hidden"
            >
              <div className="w-5 h-0.5 bg-slate-600 mb-1"></div>
              <div className="w-5 h-0.5 bg-slate-600 mb-1"></div>
              <div className="w-5 h-0.5 bg-slate-600"></div>
            </button>
            <div className="flex items-center gap-4">
              <div className="w-8 h-8 bg-blue-600 rounded-xl flex items-center justify-center text-white font-bold shadow-lg">
                M
              </div>
              <h2 className="font-bold text-slate-800">AI Analysis Center</h2>
            </div>
          </div>
          <div className="w-8 h-8 bg-slate-100 rounded-full border border-slate-200"></div>
        </header>

        <div className="flex-1 p-8 overflow-y-auto">
          <div className="max-w-3xl mx-auto space-y-6">
            <div className="text-center py-12">
              <h3 className="text-3xl font-bold text-slate-800">Welcome, Doctor</h3>
              <p className="text-slate-500">System is ready for analysis.</p>
            </div>
          </div>
        </div>

        <div className="p-8 border-t bg-white">
          <div className="max-w-3xl mx-auto flex gap-4">
            <input type="text" placeholder="Enter symptoms..." className="flex-1 border p-3 rounded-xl outline-none" />
            <button className="bg-blue-600 text-white px-6 py-2 rounded-xl font-bold">Send</button>
          </div>
        </div>
      </main>
    </div>
  )
}

export default App
