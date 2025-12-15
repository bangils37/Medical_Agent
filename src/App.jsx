import React, { useState, useRef, useEffect } from 'react'
import { 
  MessageSquare, Plus, User, Settings, Search, Send, 
  Paperclip, Mic, LogOut, ShieldCheck, Dna, Activity,
  ChevronLeft, ChevronRight, X, FileText, Zap, Info,
  Eye, EyeOff, Mail, Lock, Languages, FolderOpen,
  LayoutGrid, Library, Stethoscope, TestTube2, ScanEye,
  History, TrendingUp, FlaskConical, BrainCircuit, Menu
} from 'lucide-react'
// import { motion, AnimatePresence } from 'framer-motion' // TODO: Add animations later
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

// --- Translations ---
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
    },
    auth: {
      welcome: "Chào mừng bạn!",
      sub: "Nền tảng AI y tế thế hệ mới",
      login: "Đăng nhập",
      register: "Đăng ký",
      email_label: "Email định danh",
      pass_label: "Mật khẩu xác thực",
      forgot: "Quên mật khẩu?",
      submit_login: "Vào hệ thống",
      submit_register: "Bắt đầu ngay",
      social: "Hoặc kết nối qua"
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
        library: { title: "Medical Library", desc: "Access data from PubMed, HPO, and clinical literature." }
      }
    },
    chat: {
      initial: "MeAg system is ready. Please provide clinical data or ask a question to begin analysis.",
      ai_thinking: "Data is being processed via MeAg AI engine...",
      placeholder: "Enter symptoms or paste test results here...",
      support: "Support: PDF, JPG, DICOM, Voice",
      warning: "MeAg can provide inaccurate information. Always consult a specialist doctor."
    },
    auth: {
      welcome: "Welcome Back!",
      sub: "Next-Gen Medical AI Platform",
      login: "Login",
      register: "Register",
      email_label: "Identity Email",
      pass_label: "Authentication Password",
      forgot: "Forgot password?",
      submit_login: "Access System",
      submit_register: "Get Started",
      social: "Or connect via"
    }
  }
}

// TODO: Extract this to a separate file
const AuthModal = ({ isOpen, onClose, lang }) => {
  const [isLogin, setIsLogin] = useState(true)
  const [showPassword, setShowPassword] = useState(false)
  const t = TRANSLATIONS[lang || 'vi'].auth

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-md">
      <div className="bg-white w-full max-w-md rounded-3xl shadow-2xl overflow-hidden relative">
        <button onClick={onClose} className="absolute top-6 right-6 p-2 hover:bg-slate-100 rounded-full transition-colors">
          <X size={20} className="text-slate-400" />
        </button>
        <div className="p-8">
          <div className="text-center mb-8">
            <h2 className="text-2xl font-black text-slate-800">{t.welcome}</h2>
            <p className="text-slate-500 text-sm">{t.sub}</p>
          </div>
          
          <div className="flex bg-slate-100 p-1 rounded-xl mb-6">
            <button onClick={() => setIsLogin(true)} className={`flex-1 py-2 text-sm font-bold rounded-lg ${isLogin ? 'bg-white shadow-sm text-blue-600' : 'text-slate-500'}`}>Đăng nhập</button>
            <button onClick={() => setIsLogin(false)} className={`flex-1 py-2 text-sm font-bold rounded-lg ${!isLogin ? 'bg-white shadow-sm text-blue-600' : 'text-slate-500'}`}>Đăng ký</button>
          </div>

          <form className="space-y-4">
            <input type="email" placeholder="Email" className="w-full p-3 bg-slate-50 border border-slate-100 rounded-xl" />
            <input type="password" placeholder="Password" className="w-full p-3 bg-slate-50 border border-slate-100 rounded-xl" />
            <button className="w-full py-4 bg-blue-600 text-white rounded-xl font-bold uppercase tracking-wider shadow-lg shadow-blue-200">{isLogin ? 'Vào hệ thống' : 'Bắt đầu ngay'}</button>
          </form>
        </div>
      </div>
    </div>
  )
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
  
  const t = TRANSLATIONS[lang]
  const scrollRef = useRef(null)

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
    
    setIsStreaming(true)
    setTimeout(() => {
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: 'Đang xử lý...', 
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        metadata: { status: "Verified", engine: "MeAg-v1" }
      }])
      setIsStreaming(false)
    }, 1000)
  }

  // TODO: Add confirmation dialog
  const startNewChat = () => {
    setMessages([])
    setIsChatActive(false)
    setInputValue('')
  }

  // TODO: Extract this to a separate file
  const ActionCard = ({ icon: Icon, title, desc, color }) => (
    <div 
      onClick={() => onSend(title)}
      className="bg-white border border-slate-100 p-6 rounded-3xl shadow-sm hover:shadow-xl transition-all cursor-pointer group flex flex-col items-center text-center"
    >
      <div className={`w-12 h-12 rounded-2xl flex items-center justify-center mb-4 ${color}`}>
        <Icon size={24} />
      </div>
      <h3 className="font-bold text-slate-800 mb-1">{title}</h3>
      <p className="text-xs text-slate-400 leading-relaxed">{desc}</p>
    </div>
  )

  return (
    <div className="flex w-full h-[100dvh] bg-slate-50 overflow-hidden font-sans">
      {/* Sidebar */}
      <nav className={`h-full bg-slate-900 flex flex-col z-50 transition-all duration-300 ${isSidebarOpen ? (isMobile ? 'w-full fixed inset-0' : 'w-72') : 'w-0 overflow-hidden'}`}>
        <div className="p-6 flex items-center justify-between border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-blue-600 rounded-xl flex items-center justify-center text-white shadow-lg">
              <Dna size={16} />
            </div>
            <h1 className="font-black text-xl text-white tracking-tighter">MeAg</h1>
          </div>
          {isMobile && <button onClick={() => setSidebarOpen(false)} className="text-slate-400"><X size={24} /></button>}
        </div>

        <div className="p-4 space-y-4 flex-1 overflow-y-auto">
          <button onClick={startNewChat} className="w-full py-3 bg-blue-600 text-white rounded-xl font-bold flex items-center justify-center gap-2 hover:bg-blue-700 transition-all shadow-lg shadow-blue-900/20">
            <Plus size={18} /> {t.sidebar.new_chat}
          </button>
          
          <div className="space-y-1">
            <p className="text-[10px] font-black text-slate-500 uppercase tracking-widest px-2 mb-2">{t.sidebar.history}</p>
            <div className="p-3 bg-white/5 rounded-xl text-white text-xs font-medium cursor-pointer border border-white/10">{t.sidebar.recent.h1}</div>
          </div>
        </div>

        <div className="p-4 border-t border-white/5">
          <button onClick={() => setShowAuth(true)} className="w-full flex items-center gap-3 p-3 rounded-2xl hover:bg-white/5 transition-all group">
            <div className="w-10 h-10 bg-slate-800 rounded-full flex items-center justify-center"><User size={20} className="text-slate-400" /></div>
            <div className="flex-1 text-left truncate"><p className="text-xs font-black text-white">Bang Nguyen</p></div>
            <LogOut size={16} className="text-slate-600 group-hover:text-red-400 transition-colors" />
          </button>
        </div>
      </nav>

      <main className="flex-1 flex flex-col relative">
        <header className="h-16 border-b border-slate-200 bg-white/80 backdrop-blur-md flex items-center justify-between px-6 z-40">
          <div className="flex items-center gap-4">
            <button onClick={() => setSidebarOpen(!isSidebarOpen)} className="p-2 hover:bg-slate-100 rounded-lg text-slate-500">
              {isSidebarOpen ? <ChevronLeft size={20} /> : <Menu size={20} />}
            </button>
            <div>
              <h2 className="font-bold text-slate-800 tracking-tight">{t.header.center_name}</h2>
              <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">{t.header.secure_protocol}</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
             <div className="bg-slate-100 p-1 rounded-lg flex gap-1">
                <button onClick={() => setLang('vi')} className={`px-2 py-0.5 text-[10px] font-bold rounded-md ${lang === 'vi' ? 'bg-white shadow-sm text-blue-600' : 'text-slate-400'}`}>VI</button>
                <button onClick={() => setLang('en')} className={`px-2 py-0.5 text-[10px] font-bold rounded-md ${lang === 'en' ? 'bg-white shadow-sm text-blue-600' : 'text-slate-400'}`}>EN</button>
             </div>
          </div>
        </header>

        <div className="flex-1 overflow-y-auto p-6 relative">
          {!isChatActive ? (
            <div className="h-full flex flex-col items-center justify-center space-y-12 pb-20">
              <div className="text-center space-y-4">
                <div className="w-20 h-20 bg-blue-600 rounded-3xl flex items-center justify-center text-white shadow-2xl mx-auto mb-8">
                  <Dna size={40} />
                </div>
                <h1 className="text-4xl font-black text-slate-900 tracking-tighter">{t.dashboard.welcome}</h1>
                <p className="text-slate-500 font-medium max-w-md mx-auto">{t.dashboard.subtitle}</p>
              </div>

              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 w-full max-w-4xl">
                <ActionCard icon={FlaskConical} title={t.dashboard.cards.lab.title} desc={t.dashboard.cards.lab.desc} color="bg-emerald-50 text-emerald-600" />
                <ActionCard icon={Stethoscope} title={t.dashboard.cards.symptom.title} desc={t.dashboard.cards.symptom.desc} color="bg-blue-50 text-blue-600" />
                <ActionCard icon={ScanEye} title={t.dashboard.cards.imaging.title} desc={t.dashboard.cards.imaging.desc} color="bg-purple-50 text-purple-600" />
                <ActionCard icon={Library} title={t.dashboard.cards.library.title} desc={t.dashboard.cards.library.desc} color="bg-orange-50 text-orange-600" />
              </div>
            </div>
          ) : (
            <div className="max-w-3xl mx-auto space-y-6 pb-32">
              {messages.map((msg, i) => (
                <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`flex gap-3 max-w-[85%] ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center shadow-lg ${msg.role === 'user' ? 'bg-white text-slate-400 border border-slate-100' : 'bg-blue-600 text-white'}`}>
                      {msg.role === 'user' ? <User size={16} /> : <BrainCircuit size={16} />}
                    </div>
                    <div className={`p-4 rounded-2xl shadow-sm ${msg.role === 'user' ? 'bg-blue-600 text-white' : 'bg-white text-slate-800 border border-slate-50'}`}>
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                    </div>
                  </div>
                </div>
              ))}
              <div ref={scrollRef} />
            </div>
          )}
        </div>

        <div className="absolute bottom-8 left-0 right-0 px-6 z-30">
          <div className="max-w-3xl mx-auto relative">
             <div className="bg-white p-2 rounded-2xl border border-slate-100 shadow-xl flex items-center gap-3">
               <button className="p-2 text-slate-400 hover:text-blue-600 transition-colors"><Paperclip size={20} /></button>
               <input 
                 className="flex-1 bg-transparent border-none focus:ring-0 text-sm font-medium py-3" 
                 placeholder={t.chat.placeholder}
                 value={inputValue}
                 onChange={e => setInputValue(e.target.value)}
                 onKeyDown={e => e.key === 'Enter' && onSend()}
               />
               <button onClick={onSend} className="p-3 bg-blue-600 text-white rounded-xl shadow-lg shadow-blue-900/20 hover:scale-105 active:scale-95 transition-all"><Send size={20} /></button>
             </div>
             <p className="mt-4 text-[10px] text-center font-black text-slate-400 uppercase tracking-widest">{t.chat.warning}</p>
          </div>
        </div>
      </main>

      <AuthModal isOpen={showAuth} onClose={() => setShowAuth(false)} lang={lang} />
    </div>
  )
}

export default App
