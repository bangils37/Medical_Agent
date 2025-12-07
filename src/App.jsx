import React, { useState, useEffect, useRef } from 'react'
import { Menu, X, Plus, MessageSquare, History, User, LogOut, Dna, Stethoscope, Search, ShieldCheck, Copy, Check, ThumbsUp, ThumbsDown } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

function App() {
  const [isSidebarOpen, setSidebarOpen] = useState(true)
  const [isMounted, setIsMounted] = useState(false)
  const [input, setInput] = useState('')

  useEffect(() => {
    setIsMounted(true)
  }, [])
  const scrollRef = useRef(null)
  const bottomRef = useRef(null)
  const [messages, setMessages] = useState([
    { role: 'user', content: 'Tôi bị đau đầu vùng trán, có sao không bác sĩ?', time: '10:30' },
    { 
      role: 'assistant', 
      content: 'Chào bạn, đau đầu vùng trán có thể do nhiều nguyên nhân như căng thẳng, viêm xoang hoặc vấn đề về thị giác. Bạn có kèm theo triệu chứng nào khác không?', 
      time: '10:31',
      status: 'Verified',
      citations: [{ id: 1, text: 'Mayo Clinic - Tension Headache' }]
    }
  ])

  const handleSend = () => {
    if (!input.trim()) return

    const userMsg = { role: 'user', content: input, time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }
    setMessages(prev => [...prev, userMsg])
    setInput('')

    // SSE Streaming mock
    const eventSource = new EventSource(`/api/chat/stream?q=${encodeURIComponent(input)}`)
    
    let assistantMsg = { role: 'assistant', content: '', time: '...', status: 'Thinking' }
    setMessages(prev => [...prev, assistantMsg])

    eventSource.onmessage = (event) => {
      const data = JSON.parse(event.data)
      if (data.done) {
        eventSource.close()
        return
      }
      // Update the last message with new chunks
      setMessages(prev => {
        const last = prev[prev.length - 1]
        return [...prev.slice(0, -1), { ...last, content: last.content + data.chunk, status: null }]
      })
    }

    eventSource.onerror = () => {
      eventSource.close()
    }
  }

  useEffect(() => {
    // [Vấp ngã 1] Dùng scrollIntoView({ behavior: 'smooth' }) nhưng bị jumpy khi có ảnh lớn
    // Tạm thời fix bằng cách cuộn thẳng xuống cuối anchor div
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages])

  return (
    <div className="flex h-screen bg-slate-50 font-sans circuit-bg overflow-hidden">
      {/* Sidebar Overlay */}
      {!isSidebarOpen && (
        <div 
          className="fixed inset-0 bg-slate-900/20 backdrop-blur-sm z-[90] lg:hidden"
          onClick={() => setSidebarOpen(true)}
        ></div>
      )}

      {/* Sidebar */}
      <nav className={`fixed inset-y-0 left-0 z-[100] w-80 dark-sidebar flex flex-col p-6 transition-transform duration-300 lg:relative lg:translate-x-0 ${isSidebarOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-600 rounded-2xl flex items-center justify-center text-white shadow-lg">
              <Dna size={22} className="animate-pulse" />
            </div>
            <h1 className="text-xl font-bold text-white tracking-tight">MeAg</h1>
          </div>
          <button className="lg:hidden text-slate-400 hover:text-white" onClick={() => setSidebarOpen(false)}>
            <X size={20} />
          </button>
        </div>
        
        <div className="flex-1 space-y-4">
          <button className="w-full flex items-center gap-3 p-3 bg-blue-600 text-white rounded-xl font-bold shadow-lg shadow-blue-900/20 hover:scale-[1.02] transition-all">
            <Plus size={20} />
            New Chat
          </button>

          <div className="relative group">
            <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors">
              <Search size={14} />
            </div>
            <input 
              type="text" 
              placeholder="Search chats..." 
              className="w-full bg-white/5 border border-white/10 rounded-xl py-2 pl-9 pr-3 text-xs text-white placeholder:text-slate-600 outline-none focus:border-blue-400/50 focus:bg-white/10 focus:ring-2 focus:ring-blue-400/10 transition-all"
            />
          </div>
          
          <div className="pt-4">
            <div className="flex items-center justify-between px-2 mb-2">
              <span className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Tools</span>
              <Stethoscope size={12} className="text-slate-500" />
            </div>
            <div className="flex items-center gap-3 p-3 bg-white/5 text-slate-400 rounded-xl cursor-pointer hover:bg-white/10 hover:text-white transition-all">
              <Stethoscope size={18} />
              <span className="text-sm font-medium">Diagnostic Helper</span>
            </div>
          </div>
        </div>

        <div className="mt-auto pt-6 border-t border-white/5">
          <div className="flex items-center gap-3 p-3 rounded-2xl hover:bg-white/5 transition-all group cursor-pointer border border-transparent hover:border-white/10">
            <div className="w-10 h-10 bg-slate-800 rounded-full flex items-center justify-center group-hover:scale-110 transition-transform shadow-inner">
              <User size={20} className="text-slate-400" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-black text-white truncate">Bang Nguyen</p>
              <p className="text-[10px] font-bold text-blue-400 uppercase tracking-wider truncate">Pro Admin</p>
            </div>
            <LogOut size={16} className="text-slate-600 group-hover:text-red-400 transition-colors" />
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b bg-white/60 backdrop-blur-xl flex items-center px-4 lg:px-8 justify-between z-20">
          <div className="flex items-center gap-4">
            {!isSidebarOpen && (
              <button 
                onClick={() => setSidebarOpen(true)}
                className="p-2 hover:bg-slate-100 rounded-xl"
              >
                <Menu size={20} className="text-slate-600" />
              </button>
            )}
            <div className="flex items-center gap-4">
              <div className="w-8 h-8 bg-blue-600 rounded-xl flex items-center justify-center text-white font-bold shadow-lg">
                M
              </div>
              <h2 className="font-bold text-slate-800">AI Analysis Center</h2>
            </div>
          </div>
          <div className="w-8 h-8 bg-slate-100 rounded-full border border-slate-200"></div>
        </header>

        <div className="flex-1 p-4 lg:p-8 overflow-y-auto" ref={scrollRef}>
          <div className="max-w-3xl mx-auto space-y-6">
            {messages.map((msg, index) => (
              <div key={index} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[80%] p-4 rounded-2xl shadow-sm relative group/msg ${msg.role === 'user' ? 'bg-industrial-blue text-white' : 'bg-white border border-slate-100 text-slate-800'}`}>
                  <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover/msg:opacity-100 transition-opacity">
                    <button 
                      onClick={() => navigator.clipboard.writeText(msg.content)}
                      className="p-1.5 bg-slate-100 text-slate-400 rounded-md hover:text-slate-600 transition-colors"
                      title="Copy"
                    >
                      <Copy size={12} />
                    </button>
                    {msg.role === 'assistant' && (
                      <>
                        <button className="p-1.5 bg-slate-100 text-slate-400 rounded-md hover:text-emerald-600 transition-colors" title="Helpful">
                          <ThumbsUp size={12} />
                        </button>
                        <button className="p-1.5 bg-slate-100 text-slate-400 rounded-md hover:text-red-600 transition-colors" title="Not helpful">
                          <ThumbsDown size={12} />
                        </button>
                      </>
                    )}
                  </div>
                  
                  <div className={`text-sm font-medium ${msg.role === 'assistant' ? 'prose prose-slate prose-sm max-w-none' : ''}`}>
                    {isMounted ? (
                      <ReactMarkdown>{msg.content}</ReactMarkdown>
                    ) : (
                      <p>{msg.content}</p>
                    )}
                    {msg.role === 'assistant' && msg.status === 'Thinking' && (
                      <span className="inline-block w-1.5 h-4 ml-1 bg-blue-400 animate-pulse align-middle"></span>
                    )}
                  </div>

                  {msg.citations && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {msg.citations.map(c => (
                        <div key={c.id} className="px-2 py-1 bg-slate-100 text-[10px] font-bold text-slate-600 rounded-md border border-slate-200 cursor-help hover:bg-slate-200 transition-colors">
                          [{c.id}] {c.text}
                        </div>
                      ))}
                    </div>
                  )}
                  
                  {msg.status && (
                    <div className="mt-4 pt-4 border-t border-slate-50 flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        {msg.status === 'Verified' && (
                          <div className="flex items-center gap-1 text-[10px] font-black text-emerald-600 uppercase tracking-widest">
                            <ShieldCheck size={12} />
                            Verified
                          </div>
                        )}
                        {msg.status === 'Thinking' && (
                          <div className="flex items-center gap-1 text-[10px] font-black text-slate-400 uppercase tracking-widest animate-pulse">
                            Thinking...
                          </div>
                        )}
                      </div>
                      <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">{msg.time}</p>
                    </div>
                  )}
                  
                  {!msg.status && <p className="text-[10px] opacity-50 mt-2 text-right">{msg.time}</p>}
                </div>
              </div>
            ))}
            <div ref={bottomRef} />
          </div>
        </div>

        <div className="p-4 lg:p-8 border-t bg-white">
          <div className="max-w-3xl mx-auto flex gap-4">
            <input 
              type="text" 
              placeholder="Nhập triệu chứng..." 
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              className="flex-1 border p-3 rounded-xl outline-none focus:border-blue-600 transition-all shadow-inner" 
            />
            <button 
              onClick={handleSend}
              className="bg-blue-600 text-white px-6 py-2 rounded-xl font-bold shadow-lg shadow-blue-900/20 active:scale-95 transition-all"
            >
              Gửi
            </button>
          </div>
        </div>
      </main>
    </div>
  )
}

export default App
