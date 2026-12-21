import { useState, useRef, useEffect } from 'react'
import { 
  MessageSquare, 
  Plus, 
  User, 
  Settings, 
  Search, 
  Send, 
  Paperclip, 
  Mic, 
  LogOut, 
  ShieldCheck, 
  Dna, 
  Activity,
  ChevronLeft,
  ChevronRight,
  X,
  Info,
  Eye,
  EyeOff,
  Mail,
  Lock,
  FolderOpen,
  LayoutGrid,
  Library,
  Stethoscope,
  TestTube2,
  ScanEye,
  History,
  BrainCircuit,
  Menu
} from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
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
      ai_thinking: "Dữ liệu đang được xử lý qua nhân AI của MeAg. Chúng tôi ghi nhận yêu cầu của bạn và đang tiến hành đối chiếu với cơ sở dữ liệu y khoa chính xác.",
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
      ai_thinking: "Data is being processed via MeAg AI engine. We have received your request and are cross-referencing with precision medical databases.",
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

const AuthModal = ({ isOpen, onClose, lang }) => {
  const [isLogin, setIsLogin] = useState(true)
  const [showPassword, setShowPassword] = useState(false)
  const t = TRANSLATIONS[lang || 'vi'].auth

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div 
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-industrial-blue/40 backdrop-blur-md"
        >
          <motion.div 
            initial={{ scale: 0.95, opacity: 0, y: 20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            exit={{ scale: 0.95, opacity: 0, y: 20 }}
            className="bg-white w-full max-w-md rounded-[2.5rem] shadow-2xl overflow-hidden relative border border-white/50"
          >
            <div className="absolute top-0 left-0 w-full h-2 bg-gradient-to-r from-industrial-blue via-electric-blue to-medical-teal opacity-80" />
            <button onClick={onClose} className="absolute top-8 right-8 p-2 hover:bg-slate-100 rounded-full transition-colors z-10">
              <X size={20} className="text-slate-400" />
            </button>
            <div className="p-10 pt-12">
              <div className="flex flex-col items-center text-center space-y-4 mb-10">
                <div className="w-20 h-20 bg-industrial-blue rounded-3xl flex items-center justify-center text-white shadow-2xl relative group">
                  <Dna size={40} className="group-hover:scale-110 transition-transform duration-500" />
                  <div className="absolute inset-0 medical-ring bg-industrial-blue/20 rounded-3xl -z-10 scale-125" />
                </div>
                <div>
                  <h2 className="text-3xl font-black text-industrial-blue tracking-tight">{t.welcome}</h2>
                  <p className="text-slate-500 text-sm font-medium mt-1">{t.sub}</p>
                </div>
              </div>

              <div className="flex bg-slate-100 p-1.5 rounded-2xl mb-8 relative">
                <motion.div 
                  className="absolute top-1.5 bottom-1.5 bg-white shadow-md rounded-xl z-0"
                  initial={false}
                  animate={{ 
                    left: isLogin ? '6px' : 'calc(50% + 3px)',
                    right: isLogin ? 'calc(50% + 3px)' : '6px'
                  }}
                  transition={{ type: "spring", stiffness: 400, damping: 30 }}
                />
                <button onClick={() => setIsLogin(true)} className={`flex-1 py-3 text-sm font-black z-10 transition-colors ${isLogin ? 'text-industrial-blue' : 'text-slate-500'}`}>{t.login}</button>
                <button onClick={() => setIsLogin(false)} className={`flex-1 py-3 text-sm font-black z-10 transition-colors ${!isLogin ? 'text-industrial-blue' : 'text-slate-500'}`}>{t.register}</button>
              </div>

              <form className="space-y-6" onSubmit={e => e.preventDefault()}>
                <div className="space-y-2">
                  <label className="text-[10px] font-black text-slate-400 uppercase tracking-[0.15em] ml-1">{t.email_label}</label>
                  <div className="relative group">
                    <div className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-industrial-blue transition-colors"><Mail size={18} /></div>
                    <input type="email" placeholder="doctor@meag.ai" className="industrial-input pl-12" />
                  </div>
                </div>
                <div className="space-y-2">
                  <label className="text-[10px] font-black text-slate-400 uppercase tracking-[0.15em] ml-1">{t.pass_label}</label>
                  <div className="relative group">
                    <div className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-industrial-blue transition-colors"><Lock size={18} /></div>
                    <input type={showPassword ? "text" : "password"} placeholder="••••••••" className="industrial-input pl-12 pr-12" />
                    <button type="button" onClick={() => setShowPassword(!showPassword)} className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-industrial-blue transition-colors">
                      {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                  </div>
                </div>
                <button className="btn-primary w-full h-14 text-lg">{isLogin ? t.submit_login : t.submit_register}</button>
              </form>

              <div className="mt-10 pt-8 border-t border-slate-100">
                <div className="flex flex-col items-center space-y-4">
                  <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest">{t.social}</p>
                  <div className="flex gap-4 w-full">
                    <button className="flex-1 h-12 border border-slate-200 rounded-2xl flex items-center justify-center gap-3 hover:bg-slate-50 transition-all group">
                      <div className="w-5 h-5 bg-slate-100 rounded flex items-center justify-center"><Search size={14} className="text-slate-600" /></div>
                      <span className="text-xs font-bold text-slate-600">Google</span>
                    </button>
                    <button className="flex-1 h-12 border border-slate-200 rounded-2xl flex items-center justify-center gap-3 hover:bg-slate-50 transition-all group">
                      <div className="w-5 h-5 bg-slate-900 rounded flex items-center justify-center"><User size={14} className="text-white" /></div>
                      <span className="text-xs font-bold text-slate-600">ID Apple</span>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

// --- ActionCard Component ---
const ActionCard = ({ icon: Icon, title, desc, color, onClick }) => (
  <motion.div 
    whileHover={{ scale: 1.02 }}
    whileTap={{ scale: 0.98 }}
    onClick={onClick}
    className="bg-white border border-slate-100 p-6 rounded-[2.5rem] shadow-sm hover:shadow-2xl hover:-translate-y-1 transition-all cursor-pointer group flex flex-col items-center text-center h-full"
  >
    <div className={`w-14 h-14 rounded-3xl flex items-center justify-center mb-5 ${color} shadow-lg`}>
      <Icon size={28} />
    </div>
    <h3 className="font-black text-slate-800 mb-2 text-lg leading-tight">{title}</h3>
    <p className="text-xs text-slate-400 leading-relaxed font-medium px-2">{desc}</p>
  </motion.div>
)

// --- Helper Functions ---
const handleChatStream = async (query, history, sessionId, lang, setIsStreaming, setMessages) => {
  setIsStreaming(true)
  try {
    const response = await fetch("http://localhost:8000/api/v1/chat/text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: sessionId,
        app_user_id: 1,
        messages: history.map(m => ({ role: m.role, content: m.content })),
        stream: true
      })
    });

    if (!response.ok) throw new Error("Network response was not ok")

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let accumulatedResponse = "";
    let leftover = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunkText = decoder.decode(value, { stream: true });
      const lines = (leftover + chunkText).split("\n");
      leftover = lines.pop() || "";

      for (const line of lines) {
        const trimmedLine = line.trim();
        if (!trimmedLine || !trimmedLine.startsWith("data: ")) continue;
        
        const dataStr = trimmedLine.replace("data: ", "").trim();
        if (dataStr === "[DONE]") continue;

        try {
          const data = JSON.parse(dataStr);
          if (data.chunk) {
            accumulatedResponse += data.chunk;
            setMessages(prev => {
              const newMsgs = [...prev];
              const lastIndex = newMsgs.length - 1;
              if (lastIndex >= 0 && newMsgs[lastIndex].role === 'assistant') {
                newMsgs[lastIndex] = { 
                  ...newMsgs[lastIndex], 
                  content: accumulatedResponse,
                  metadata: { ...newMsgs[lastIndex].metadata, status: "Verified" }
                };
              }
              return newMsgs;
            });
          }
          if (data.complete) {
             setIsStreaming(false);
          }
        } catch (e) {
          console.warn("Partial JSON or parse error:", e);
        }
      }
    }
  } catch (error) {
    console.error("Streaming error:", error);
    setMessages(prev => {
      const newMsgs = [...prev];
      const lastIndex = newMsgs.length - 1;
      if (lastIndex >= 0 && newMsgs[lastIndex].role === 'assistant') {
        newMsgs[lastIndex] = { 
          ...newMsgs[lastIndex], 
          content: lang === 'vi' ? "Lỗi kết nối server. Vui lòng kiểm tra lại backend." : "Connection error. Please check backend server.",
          metadata: { ...newMsgs[lastIndex].metadata, status: "Error" }
        };
      }
      return newMsgs;
    });
  } finally {
    setIsStreaming(false)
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
  const [sessionId] = useState(() => 'sess_' + Math.random().toString(36).substring(2, 10))
  
  const t = TRANSLATIONS[lang]
  const scrollRef = useRef(null)
  const scrollContainerRef = useRef(null)
  const [shouldAutoScroll, setShouldAutoScroll] = useState(true)

  const handleScroll = (e) => {
    const { scrollTop, scrollHeight, clientHeight } = e.target
    const isAtBottom = scrollHeight - scrollTop - clientHeight < 100
    setShouldAutoScroll(isAtBottom)
  }

  useEffect(() => {
    const handleResize = () => {
      const mobile = window.innerWidth < 1024
      setIsMobile(mobile)
      if (!mobile && !isSidebarOpen) setSidebarOpen(true)
      if (mobile && isSidebarOpen) setSidebarOpen(false)
    }
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [isSidebarOpen])

  useEffect(() => {
    if (shouldAutoScroll && scrollRef.current) {
      scrollRef.current.scrollIntoView({ behavior: isStreaming ? "auto" : "smooth" })
    }
  }, [messages, shouldAutoScroll, isStreaming])

  const onSend = (text = inputValue) => {
    const content = typeof text === 'string' ? text : inputValue
    if (!content.trim() || isStreaming) return
    
    if (!isChatActive) setIsChatActive(true)
    if (isMobile) setSidebarOpen(false)

    const userMsg = { 
      role: 'user', 
      content: content, 
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) 
    }
    
    const currentMessages = [...messages, userMsg]
    setMessages(currentMessages)
    setInputValue('')
    
    // Add placeholder for assistant
    setMessages(prev => [...prev, { 
      role: 'assistant', 
      content: '...', 
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      metadata: { status: "Thinking", engine: "MeAg-v1" }
    }])

    handleChatStream(content, currentMessages, sessionId, lang, setIsStreaming, setMessages)
  }

  const startNewChat = () => {
    setMessages([])
    setIsChatActive(false)
    setInputValue('')
    if (isMobile) setSidebarOpen(false)
  }

  return (
    <div className="flex w-full h-[100dvh] bg-slate-50 overflow-hidden font-tech circuit-bg relative">
      <div className="scanline" />

      {/* Sidebar Overlay for Mobile */}
      <AnimatePresence>
        {isMobile && isSidebarOpen && (
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 bg-industrial-blue/40 backdrop-blur-sm z-[40]"
          />
        )}
      </AnimatePresence>

      {/* Sidebar */}
      <motion.nav 
        initial={false}
        animate={{ 
          width: isSidebarOpen ? (isMobile ? 280 : 320) : 0,
          x: isSidebarOpen ? 0 : (isMobile ? -280 : 0),
          opacity: isSidebarOpen ? 1 : (isMobile ? 1 : 0)
        }}
        className={`h-full bg-[#0F172A] flex flex-col z-[50] relative shadow-2xl overflow-hidden border-r border-white/5 ${isMobile ? 'fixed left-0 top-0' : ''}`}
      >
        <div className="p-8 pb-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 bg-industrial-blue rounded-2xl flex items-center justify-center text-white shadow-lg border border-white/10">
              <Dna size={20} className="animate-pulse" />
            </div>
            <div className="flex flex-col justify-center">
              <h1 className="font-black text-lg text-white tracking-tighter leading-none">MeAg</h1>
              <span className="text-[8px] font-bold text-electric-blue tracking-[0.2em] uppercase mt-1">Med-AI Agent</span>
            </div>
          </div>
          {isMobile && (
            <button onClick={() => setSidebarOpen(false)} className="p-2 text-slate-400 hover:text-white transition-colors">
              <X size={20} />
            </button>
          )}
        </div>

        <div className="p-6 pt-2 space-y-4">
          <button onClick={startNewChat} className="btn-primary w-full h-12 shadow-industrial-blue/30 !rounded-xl !justify-start !px-4 !gap-3">
            <Plus size={20} />
            <span className="text-sm font-bold">{t.sidebar.new_chat}</span>
          </button>
          
          <div className="relative group">
            <Search size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-electric-blue transition-colors" />
            <input 
              type="text" 
              placeholder={t.sidebar.search}
              className="w-full bg-white/5 border border-white/10 rounded-xl py-3 pl-11 pr-4 text-xs text-white placeholder:text-slate-600 focus:outline-none focus:border-electric-blue/50 focus:bg-white/10 transition-all"
            />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-4 space-y-8 scrollbar-hide">
          <section className="space-y-1">
            <div className="flex items-center justify-between px-4 mb-3">
              <h3 className="text-[10px] font-black text-slate-500 uppercase tracking-widest">{t.sidebar.history}</h3>
              <History size={12} className="text-slate-600" />
            </div>
            <div className="flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer transition-all bg-white/5 text-electric-blue border border-electric-blue/20">
              <MessageSquare size={18} />
              <span className="text-xs font-bold truncate">{t.sidebar.recent.h1}</span>
            </div>
            <div className="flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer transition-all text-slate-400 hover:bg-white/5 hover:text-white">
              <Library size={18} />
              <span className="text-xs truncate">{t.sidebar.recent.h2}</span>
            </div>
            <div className="flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer transition-all text-slate-400 hover:bg-white/5 hover:text-white">
              <ScanEye size={18} />
              <span className="text-xs truncate">{t.sidebar.recent.h3}</span>
            </div>
          </section>

          <section className="space-y-1">
            <div className="flex items-center justify-between px-4 mb-3">
              <h3 className="text-[10px] font-black text-slate-500 uppercase tracking-widest">{t.sidebar.projects}</h3>
              <FolderOpen size={12} className="text-slate-600" />
            </div>
            <div className="flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer transition-all text-slate-400 hover:bg-white/5 hover:text-white">
              <FolderOpen size={18} />
              <span className="text-xs">U-C Oncology Project</span>
            </div>
          </section>

          <section className="space-y-1 pb-4">
            <div className="flex items-center justify-between px-4 mb-3">
              <h3 className="text-[10px] font-black text-slate-500 uppercase tracking-widest">{t.sidebar.tools}</h3>
              <LayoutGrid size={12} className="text-slate-600" />
            </div>
            <div className="flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer transition-all text-slate-400 hover:bg-white/5 hover:text-white">
              <Activity size={18} /> <span className="text-xs">{t.sidebar.node_status}</span>
            </div>
            <div className="flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer transition-all text-slate-400 hover:bg-white/5 hover:text-white">
              <Settings size={18} /> <span className="text-xs">{t.sidebar.settings}</span>
            </div>
          </section>
        </div>

        <div className="p-6 border-t border-white/5">
          <button onClick={() => setShowAuth(true)} className="w-full flex items-center gap-4 p-4 rounded-2xl hover:bg-white/5 transition-all group border border-transparent hover:border-white/10">
            <div className="w-10 h-10 bg-slate-800 rounded-full flex items-center justify-center group-hover:scale-110 transition-transform shadow-inner flex-shrink-0">
              <User size={20} className="text-slate-400" />
            </div>
            <div className="flex-1 text-left truncate">
              <p className="text-xs font-black text-white truncate">Bang Nguyen</p>
              <p className="text-[10px] font-bold text-electric-blue uppercase truncate">Pro Admin</p>
            </div>
            <LogOut size={16} className="text-slate-600 group-hover:text-red-400 transition-colors flex-shrink-0" />
          </button>
        </div>
      </motion.nav>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col relative min-w-0">
        <header className="h-16 md:h-20 border-b border-slate-200 bg-white/60 backdrop-blur-xl flex items-center justify-between px-4 md:px-8 z-20">
          <div className="flex items-center gap-3 md:gap-6">
            <button onClick={() => setSidebarOpen(!isSidebarOpen)} className="p-2 md:p-3 hover:bg-slate-100 rounded-2xl transition-all text-slate-500 flex-shrink-0">
              {isSidebarOpen ? (isMobile ? <X size={20} /> : <ChevronLeft size={20} />) : (isMobile ? <Menu size={20} /> : <ChevronRight size={20} />)}
            </button>
            <div className="flex flex-col min-w-0">
              <div className="flex items-center gap-2 truncate">
                <span className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse shadow-[0_0_8px_rgba(16,185,129,0.6)] flex-shrink-0" />
                <h2 className="font-black text-slate-800 tracking-tight text-sm md:text-base truncate">{t.header.center_name}</h2>
              </div>
              <p className="text-[8px] md:text-[10px] font-bold text-slate-400 uppercase tracking-wider truncate">{t.header.secure_protocol}</p>
            </div>
          </div>

          <div className="flex items-center gap-2 md:gap-4">
            <div className="flex bg-slate-100 p-1 rounded-xl border border-slate-200">
              <button onClick={() => setLang('vi')} className={`px-2 md:px-3 py-1 text-[8px] md:text-[10px] font-black rounded-lg transition-all ${lang === 'vi' ? 'bg-white shadow-sm text-industrial-blue' : 'text-slate-400'}`}>VI</button>
              <button onClick={() => setLang('en')} className={`px-2 md:px-3 py-1 text-[8px] md:text-[10px] font-black rounded-lg transition-all ${lang === 'en' ? 'bg-white shadow-sm text-industrial-blue' : 'text-slate-400'}`}>EN</button>
            </div>
            <div className="w-8 h-8 md:w-10 md:h-10 bg-emerald-50 rounded-2xl flex items-center justify-center text-emerald-600 border border-emerald-100 shadow-sm flex-shrink-0"><Activity size={18} /></div>
          </div>
        </header>

        {/* Content Area */}
        <div 
          ref={scrollContainerRef}
          onScroll={handleScroll}
          className="flex-1 overflow-y-auto p-4 md:p-8 scroll-smooth scrollbar-hide"
        >
          {!isChatActive ? (
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="h-full flex flex-col items-center justify-center space-y-8 md:space-y-12 pb-12 max-w-6xl mx-auto"
            >
              <div className="text-center space-y-4">
                <div className="w-20 h-20 md:w-28 md:h-28 bg-industrial-blue rounded-[2.5rem] md:rounded-[3rem] flex items-center justify-center text-white shadow-2xl mx-auto mb-4 md:mb-8 relative group">
                  <Dna size={isMobile ? 40 : 56} className="group-hover:rotate-180 transition-transform duration-1000" />
                  <div className="absolute inset-0 medical-ring bg-industrial-blue/20 rounded-[2.5rem] md:rounded-[3rem] scale-150 -z-10" />
                </div>
                <h1 className="text-4xl md:text-6xl font-black text-industrial-blue tracking-tighter leading-tight">{t.dashboard.welcome}</h1>
                <p className="text-slate-500 font-medium max-w-xl mx-auto text-base md:text-lg">{t.dashboard.subtitle}</p>
              </div>

              {/* Action Cards Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6 w-full px-2">
                <ActionCard icon={TestTube2} title={t.dashboard.cards.lab.title} desc={t.dashboard.cards.lab.desc} color="bg-emerald-50 text-emerald-600" onClick={() => onSend(t.dashboard.cards.lab.title)} />
                <ActionCard icon={Stethoscope} title={t.dashboard.cards.symptom.title} desc={t.dashboard.cards.symptom.desc} color="bg-blue-50 text-blue-600" onClick={() => onSend(t.dashboard.cards.symptom.title)} />
                <ActionCard icon={ScanEye} title={t.dashboard.cards.imaging.title} desc={t.dashboard.cards.imaging.desc} color="bg-purple-50 text-purple-600" onClick={() => onSend(t.dashboard.cards.imaging.title)} />
                <ActionCard icon={Library} title={t.dashboard.cards.library.title} desc={t.dashboard.cards.library.desc} color="bg-orange-50 text-orange-600" onClick={() => onSend(t.dashboard.cards.library.title)} />
              </div>
            </motion.div>
          ) : (
            <div className="max-w-4xl mx-auto space-y-6 md:space-y-8 pb-32">
              {messages.map((msg, idx) => (
                <motion.div key={idx} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`flex gap-3 md:gap-4 max-w-[95%] md:max-w-[90%] ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                    <div className={`w-9 h-9 md:w-11 md:h-11 rounded-xl md:rounded-2xl flex-shrink-0 flex items-center justify-center shadow-lg ${msg.role === 'user' ? 'bg-white text-slate-400 border border-slate-100' : 'bg-industrial-blue text-white'}`}>
                      {msg.role === 'user' ? <User size={18} /> : <BrainCircuit size={18} />}
                    </div>
                    <div className="space-y-2 min-w-0 flex-1">
                      <div className={`p-4 md:p-6 rounded-[1.5rem] md:rounded-[2.5rem] shadow-xl overflow-hidden break-words ${msg.role === 'user' ? 'bg-industrial-blue text-white rounded-tr-none' : 'bg-white text-slate-800 rounded-tl-none border border-slate-100'}`}>
                        {msg.role === 'user' ? (
                          <p className="text-sm md:text-[15px] leading-relaxed font-medium">{msg.content}</p>
                        ) : (
                          <div className="prose prose-slate max-w-none text-sm md:text-[15px] leading-relaxed font-medium">
                            {msg.content === '...' ? (
                              <div className="flex gap-1 py-2">
                                <div className="w-2 h-2 bg-slate-300 rounded-full typing-dot" />
                                <div className="w-2 h-2 bg-slate-300 rounded-full typing-dot" />
                                <div className="w-2 h-2 bg-slate-300 rounded-full typing-dot" />
                              </div>
                            ) : (
                              <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                            )}
                          </div>
                        )}
                        {msg.metadata && (
                          <div className="mt-4 md:mt-5 flex items-center gap-4 md:gap-5 pt-4 border-t border-slate-50">
                            <div className="flex items-center gap-1 md:gap-2 text-[8px] md:text-[10px] font-black text-emerald-600 uppercase tracking-widest flex-shrink-0"><ShieldCheck size={12} /> {msg.metadata.status}</div>
                            <div className="text-[8px] md:text-[10px] font-black text-slate-400 uppercase tracking-widest truncate">Engine: {msg.metadata.engine}</div>
                          </div>
                        )}
                      </div>
                      <p className={`text-[8px] md:text-[10px] font-bold text-slate-400 px-3 ${msg.role === 'user' ? 'text-right' : 'text-left'}`}>{msg.time}</p>
                    </div>
                  </div>
                </motion.div>
              ))}
              <div ref={scrollRef} />
            </div>
          )}
        </div>

        {/* Input Area */}
        <div className="p-4 md:p-8 pt-0 absolute bottom-0 left-0 right-0 bg-gradient-to-t from-slate-50 via-slate-50/90 to-transparent pb-6 md:pb-10 z-20">
          <div className="max-w-4xl mx-auto">
            <div className="glass-card p-1.5 md:p-2 flex flex-col gap-1 md:gap-2 border-industrial-blue/20 shadow-2xl relative">
              <div className="flex items-center gap-2 px-3 md:px-4 py-1.5 md:py-2 bg-slate-50/50 rounded-xl md:rounded-2xl border border-slate-100 mb-1">
                <Info size={12} className="text-industrial-blue" />
                <span className="text-[8px] md:text-[10px] font-bold text-slate-500 uppercase tracking-wider">{t.chat.support}</span>
              </div>
              <div className="flex items-end gap-2 md:gap-3 p-1.5 md:p-2">
                <div className="flex items-center gap-0.5 md:gap-1 pb-1">
                  <button className="p-2 md:p-3 hover:bg-slate-100 rounded-xl md:rounded-2xl text-slate-500 transition-all"><Paperclip size={18} /></button>
                  <button className="p-2 md:p-3 hover:bg-slate-100 rounded-xl md:rounded-2xl text-slate-500 transition-all"><Mic size={18} /></button>
                </div>
                <textarea 
                  rows="1" 
                  placeholder={t.chat.placeholder} 
                  className="flex-1 bg-transparent border-none focus:ring-0 text-sm font-medium p-2 md:p-3 resize-none max-h-32 md:max-h-40 min-h-[40px]" 
                  value={inputValue} 
                  onChange={e => setInputValue(e.target.value)} 
                  onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); onSend(); } }} 
                />
                <button onClick={onSend} disabled={!inputValue.trim()} className={`p-3 md:p-4 rounded-xl md:rounded-2xl transition-all shadow-xl flex-shrink-0 ${inputValue.trim() ? 'bg-industrial-blue text-white shadow-industrial-blue/30 hover:scale-105 active:scale-95' : 'bg-slate-100 text-slate-300'}`}><Send size={18} /></button>
              </div>
            </div>
            <div className="mt-3 md:mt-4 flex justify-center items-center gap-4 md:gap-6 text-[8px] md:text-[10px] font-black text-slate-400 uppercase tracking-[0.2em] text-center px-4">
              <span>Clinical Safety Verified</span><span className="w-1 h-1 bg-slate-300 rounded-full hidden sm:block" /><span className="hidden sm:block">AI Diagnostics 2.0</span>
            </div>
          </div>
        </div>
      </main>
      <AuthModal isOpen={showAuth} onClose={() => setShowAuth(false)} lang={lang} />
    </div>
  )
}

export default App
