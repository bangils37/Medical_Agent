import React, { useState, useRef, useEffect } from 'react'
import { 
  MessageSquare, Plus, User, Settings, Search, Send, 
  Paperclip, Mic, LogOut, ShieldCheck, Dna, Activity,
  ChevronLeft, ChevronRight, X, FileText, Zap, Info,
  Menu, BrainCircuit, Activity as ActivityIcon,
  FlaskConical, Stethoscope, ScanEye, Library
} from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import ActionCard from './components/ActionCard'
import AuthModal from './components/AuthModal'
import Breadcrumbs from './components/Breadcrumbs'
import LangGraphVisualizer from './components/LangGraphVisualizer'

const TRANSLATIONS = {
  vi: {
    sidebar: {
      new_chat: "Đoạn chat mới",
      search: "Tìm kiếm đoạn chat",
      projects: "Dự án y tế",
      history: "Gần đây",
      tools: "Công cụ chuyên dụng",
      settings: "Cài đặt",
      node_status: "Trạng thái Node",
      guest: "Khách",
      login_now: "Đăng nhập",
      recent: {
        h1: "Phân tích HPO - BN Nguyễn Văn A",
        h2: "Tra cứu PubMed: Kháng kháng sinh",
        h3: "Đọc kết quả X-Quang phổi #102"
      }
    },
    header: {
      center_name: "Trung tâm Phân tích AI",
      secure_protocol: "Protocol: Medical-Secure-v4.2",
      live_diag: "Chẩn đoán trực tiếp"
    },
    dashboard: {
      welcome: "Xin chào, Bác sĩ",
      subtitle: "Hệ thống AI MeAg đã sẵn sàng hỗ trợ phân tích lâm sàng chuyên sâu.",
      search_placeholder: "Tìm kiếm triệu chứng, bệnh lý hoặc thuật ngữ y khoa...",
      cards: {
        lab: { title: "Phân tích Xét nghiệm", desc: "Diễn giải kết quả huyết học, sinh hóa, và giải phẫu bệnh." },
        symptom: { title: "Chẩn đoán Sơ bộ", desc: "Phân tích triệu chứng và đề xuất hướng chẩn đoán phân biệt." },
        imaging: { title: "Chẩn đoán Hình ảnh", desc: "Phân tích MRI, CT, X-Quang qua nhân AI chuyên dụng." },
        library: { title: "Thư viện Y khoa", desc: "Truy xuất dữ liệu từ PubMed, HPO và thư viện y văn." }
      }
    },
    chat: {
      initial: "Hệ thống MeAg đã sẵn sàng. Vui lòng cung cấp dữ liệu lâm sàng hoặc đặt câu hỏi để bắt đầu phân tích.",
      ai_thinking: "Dữ liệu đang được xử lý qua nhân AI của MeAg...",
      placeholder: "Nhập triệu chứng hoặc dán kết quả xét nghiệm tại đây...",
      support: "Hỗ trợ: PDF, JPG, DICOM, Voice",
      warning: "MeAg có thể đưa ra thông tin không chính xác. Luôn tham vấn ý kiến bác sĩ chuyên môn."
    }
  },
  en: {
    sidebar: {
      new_chat: "New Chat",
      search: "Search chats",
      projects: "Medical Projects",
      history: "Recent",
      tools: "Specialized Tools",
      settings: "Settings",
      node_status: "Node Status",
      guest: "Guest",
      login_now: "Login",
      recent: {
        h1: "HPO Analysis - Patient A",
        h2: "PubMed: Antibiotic Resistance",
        h3: "Lung X-Ray Interpretation #102"
      }
    },
    header: {
      center_name: "AI Analysis Center",
      secure_protocol: "Protocol: Medical-Secure-v4.2",
      live_diag: "Live Diagnostics"
    },
    dashboard: {
      welcome: "Welcome, Doctor",
      subtitle: "MeAg AI is ready to assist with professional clinical analysis.",
      search_placeholder: "Search symptoms, diseases, or medical terms...",
      cards: {
        lab: { title: "Lab Analysis", desc: "Interpret hematology, biochemistry, and pathology results." },
        symptom: { title: "Symptom Checker", desc: "Analyze symptoms and suggest differential diagnoses." },
        imaging: { title: "Imaging AI", desc: "Analyze MRI, CT, and X-Ray via specialized AI engines." },
        library: { title: "Medical Library", desc: "Access data from PubMed, HPO and clinical literature." }
      }
    },
    chat: {
      initial: "MeAg system is ready. Please provide clinical data or ask a question to begin analysis.",
      ai_thinking: "Data is being processed via MeAg AI engine...",
      placeholder: "Enter symptoms or paste test results here...",
      support: "Support: PDF, JPG, DICOM, Voice",
      warning: "MeAg can provide inaccurate information. Always consult a specialist doctor."
    }
  }
}

function App() {
  const [lang, setLang] = useState('vi')
  const [isSidebarOpen, setSidebarOpen] = useState(window.innerWidth >= 1024)
  const [messages, setMessages] = useState([])
  const [inputValue, setInputValue] = useState('')
  const [showAuth, setShowAuth] = useState(false)
  const [isChatActive, setIsChatActive] = useState(false)
  const [isMobile, setIsMobile] = useState(window.innerWidth < 1024)
  const [isStreaming, setIsStreaming] = useState(false)
  const [showVisualizer, setShowVisualizer] = useState(false)
  
  const t = TRANSLATIONS[lang]
  const scrollRef = useRef(null)

  const [traceSteps, setTraceSteps] = useState([
    { label: 'Yêu cầu đầu vào', type: 'action', active: true },
    { label: 'Phân tích thực thể', type: 'process', active: false },
    { label: 'Truy xuất PubMed', type: 'process', active: false },
    { label: 'Tổng hợp kết luận', type: 'result', active: false },
  ])

  useEffect(() => {
    const handleResize = () => {
      const mobile = window.innerWidth < 1024
      setIsMobile(mobile)
      if (!mobile && !isSidebarOpen) setSidebarOpen(true)
    }
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [isSidebarOpen])

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollIntoView({ behavior: "smooth" })
    }
  }, [messages])

  const onSend = (text = inputValue) => {
    const content = typeof text === 'string' ? text : inputValue
    if (!content.trim() || isStreaming) return
    
    if (!isChatActive) setIsChatActive(true)
    const userMsg = { role: 'user', content: content, time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }
    setMessages(prev => [...prev, userMsg])
    setInputValue('')
    
    // Mock Streaming
    setIsStreaming(true)
    setTimeout(() => {
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: 'Đang phân tích dữ liệu lâm sàng...', 
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        metadata: { status: "Verified", engine: "MeAg-v2" }
      }])
      setIsStreaming(false)
    }, 1500)
  }

  const startNewChat = () => {
    if (window.confirm("Bạn có chắc muốn xóa lịch sử chat và bắt đầu mới?")) {
      setMessages([])
      setIsChatActive(false)
      setInputValue('')
    }
  }

  return (
    <div className="flex w-full h-[100dvh] bg-slate-50 overflow-hidden font-sans relative">
      {/* Sidebar */}
      <motion.nav 
        animate={{ width: isSidebarOpen ? (isMobile ? '100%' : 300) : 0 }}
        className={`h-full bg-slate-900 flex flex-col z-50 overflow-hidden ${isMobile && !isSidebarOpen ? 'hidden' : ''} ${isMobile ? 'fixed inset-0' : 'relative'}`}
      >
        <div className="p-6 flex items-center justify-between border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-600 rounded-2xl flex items-center justify-center text-white shadow-lg">
              <Dna size={20} />
            </div>
            <h1 className="font-black text-xl text-white tracking-tighter">MeAg</h1>
          </div>
          {isMobile && <button onClick={() => setSidebarOpen(false)} className="text-slate-400"><X size={24} /></button>}
        </div>

        <div className="p-4 space-y-4 flex-1 overflow-y-auto">
          <button onClick={startNewChat} className="w-full py-3 bg-blue-600/10 text-blue-400 rounded-xl font-bold flex items-center justify-center gap-2 hover:bg-blue-600/20 transition-all border border-blue-600/20">
            <Plus size={18} /> {t.sidebar.new_chat}
          </button>
          
          <div className="space-y-1">
            <p className="text-[10px] font-black text-slate-500 uppercase tracking-widest px-2 mb-2">{t.sidebar.history}</p>
            <div className="p-3 bg-white/5 rounded-xl text-white text-xs font-medium cursor-pointer border border-white/10">{t.sidebar.recent.h1}</div>
          </div>
          
          <div className="pt-4 space-y-1 border-t border-white/5">
             <button onClick={() => setShowVisualizer(!showVisualizer)} className="w-full flex items-center gap-3 p-3 rounded-xl text-slate-400 hover:bg-white/5 hover:text-white transition-all text-xs font-bold">
               <ActivityIcon size={18} /> {t.sidebar.node_status}
             </button>
             <button className="w-full flex items-center gap-3 p-3 rounded-xl text-slate-400 hover:bg-white/5 hover:text-white transition-all text-xs font-bold">
               <Settings size={18} /> {t.sidebar.settings}
             </button>
          </div>
        </div>

        <div className="p-4 border-t border-white/5">
          <button onClick={() => setShowAuth(true)} className="w-full flex items-center gap-3 p-3 rounded-2xl hover:bg-white/5 transition-all group">
            <div className="w-10 h-10 bg-slate-800 rounded-full flex items-center justify-center"><User size={20} className="text-slate-400" /></div>
            <div className="flex-1 text-left"><p className="text-xs font-black text-white">Bang Nguyen</p></div>
            <LogOut size={16} className="text-slate-600 group-hover:text-red-400 transition-colors" />
          </button>
        </div>
      </motion.nav>

      <main className="flex-1 flex flex-col relative">
        <header className="h-20 border-b border-slate-200 bg-white/80 backdrop-blur-md flex items-center justify-between px-8 z-40">
          <div className="flex items-center gap-4">
            <button onClick={() => setSidebarOpen(!isSidebarOpen)} className="p-2 hover:bg-slate-100 rounded-xl text-slate-500">
              {isSidebarOpen ? <ChevronLeft size={20} /> : <Menu size={20} />}
            </button>
            <div>
              <h2 className="font-black text-slate-800 tracking-tight">{t.header.center_name}</h2>
              <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">{t.header.secure_protocol}</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
             <div className="bg-slate-100 p-1 rounded-xl flex gap-1">
                <button onClick={() => setLang('vi')} className={`px-3 py-1 text-[10px] font-black rounded-lg transition-all ${lang === 'vi' ? 'bg-white shadow-sm text-blue-600' : 'text-slate-400'}`}>VI</button>
                <button onClick={() => setLang('en')} className={`px-3 py-1 text-[10px] font-black rounded-lg transition-all ${lang === 'en' ? 'bg-white shadow-sm text-blue-600' : 'text-slate-400'}`}>EN</button>
             </div>
          </div>
        </header>

        {isChatActive && <Breadcrumbs steps={traceSteps} />}

        <div className="flex-1 overflow-y-auto p-8 relative scrollbar-hide">
          {!isChatActive ? (
            <div className="h-full flex flex-col items-center justify-center space-y-12 pb-20">
              <div className="text-center space-y-4">
                <div className="w-24 h-24 bg-blue-600 rounded-[2.5rem] flex items-center justify-center text-white shadow-2xl mx-auto mb-8 relative group">
                  <Dna size={48} className="group-hover:rotate-180 transition-transform duration-1000" />
                  <div className="absolute inset-0 bg-blue-600/20 rounded-[2.5rem] scale-150 animate-pulse -z-10" />
                </div>
                <h1 className="text-5xl font-black text-slate-900 tracking-tighter leading-tight">{t.dashboard.welcome}</h1>
                <p className="text-slate-500 font-medium max-w-xl mx-auto text-lg">{t.dashboard.subtitle}</p>
              </div>

              <div className="grid grid-cols-2 lg:grid-cols-4 gap-6 w-full max-w-5xl">
                <ActionCard icon={FlaskConical} title={t.dashboard.cards.lab.title} description={t.dashboard.cards.lab.desc} />
                <ActionCard icon={Stethoscope} title={t.dashboard.cards.symptom.title} description={t.dashboard.cards.symptom.desc} />
                <ActionCard icon={ScanEye} title={t.dashboard.cards.imaging.title} description={t.dashboard.cards.imaging.desc} />
                <ActionCard icon={Library} title={t.dashboard.cards.library.title} description={t.dashboard.cards.library.desc} />
              </div>
            </div>
          ) : (
            <div className="max-w-4xl mx-auto space-y-8 pb-40 flex">
              <div className="flex-1 space-y-8">
                {messages.map((msg, i) => (
                  <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div className={`flex gap-4 max-w-[85%] ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                      <div className={`w-10 h-10 rounded-2xl flex items-center justify-center shadow-lg ${msg.role === 'user' ? 'bg-white text-slate-400 border border-slate-100' : 'bg-blue-600 text-white'}`}>
                        {msg.role === 'user' ? <User size={18} /> : <BrainCircuit size={18} />}
                      </div>
                      <div className={`p-6 rounded-[2rem] shadow-xl ${msg.role === 'user' ? 'bg-blue-600 text-white rounded-tr-none' : 'bg-white text-slate-800 rounded-tl-none border border-slate-50'}`}>
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                        {msg.metadata && (
                          <div className="mt-4 pt-4 border-t border-slate-50 flex items-center gap-4 text-[10px] font-black uppercase tracking-widest text-slate-400">
                            <span className="text-blue-600 flex items-center gap-1"><ShieldCheck size={12} /> {msg.metadata.status}</span>
                            <span>Engine: {msg.metadata.engine}</span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
                <div ref={scrollRef} />
              </div>

              <AnimatePresence>
                {showVisualizer && (
                  <motion.div 
                    initial={{ width: 0, opacity: 0, x: 20 }}
                    animate={{ width: 320, opacity: 1, x: 0 }}
                    exit={{ width: 0, opacity: 0, x: 20 }}
                    className="hidden lg:block ml-8"
                  >
                    <LangGraphVisualizer nodes={[{id: 'input', label: 'Input'}, {id: 'process', label: 'Analysis'}, {id: 'output', label: 'Output'}]} activeNode="process" />
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          )}
        </div>

        <div className="absolute bottom-10 left-0 right-0 px-8 z-30">
          <div className="max-w-4xl mx-auto relative">
             <div className="bg-white/80 backdrop-blur-2xl p-2 rounded-3xl border border-slate-100 shadow-2xl flex items-center gap-3">
               <button className="p-3 text-slate-400 hover:text-blue-600 transition-colors"><Paperclip size={20} /></button>
               <input 
                 className="flex-1 bg-transparent border-none focus:ring-0 text-sm font-medium py-3" 
                 placeholder={t.chat.placeholder}
                 value={inputValue}
                 onChange={e => setInputValue(e.target.value)}
                 onKeyDown={e => e.key === 'Enter' && onSend()}
               />
               <button onClick={onSend} className="p-3 bg-blue-600 text-white rounded-2xl shadow-lg shadow-blue-900/20 hover:scale-105 active:scale-95 transition-all"><Send size={20} /></button>
             </div>
             <p className="mt-4 text-[10px] text-center font-black text-slate-400 uppercase tracking-widest">{t.chat.warning}</p>
          </div>
        </div>
      </main>

      <AuthModal isOpen={showAuth} onClose={() => setShowAuth(false)} />
    </div>
  )
}

export default App
