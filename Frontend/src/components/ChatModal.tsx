import { AnimatePresence, motion } from 'framer-motion';
import { ShieldCheck, FileText, MessageCircle, X, Send, ChevronDown, ChevronUp } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

interface ChatMessage {
  id: number;
  role: 'assistant' | 'user';
  title?: string;
  text: string;
  source?: string;
  confidence?: string;
  highlight?: string;
}

interface ChatModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const suggestions = [
  'Explain latest RBI update',
  'What is high-risk change?',
  'Show pending reports',
  'Why was that flagged?',
];

const initialMessages: ChatMessage[] = [
  {
    id: 1,
    role: 'assistant',
    title: 'RegIntel Brief',
    text: 'RBI clause RBI-LM-021 now requires 45-day notice before interest rate changes. Loan and deposit policy drafts need updates.',
    source: 'RBI-LM-021 | Page 41',
    confidence: '94%',
    highlight: '"Banks must notify customers 45 days before interest rate revision and publish clause evidence."',
  },
  {
    id: 2,
    role: 'user',
    text: 'Why does this trigger a high-risk label?',
  },
  {
    id: 3,
    role: 'assistant',
    text: 'Any rate change without sufficient notice exposes the bank to regulatory penalty and customer disputes. The risk engine uses clause severity + product mapping to label this High — ₹50L penalty window.',
    source: 'Impact Engine • Loans → Pricing',
    confidence: '91%',
  },
];

const statusCycle = ['Analyzing regulation…', 'Detecting changes…', 'Generating response…'];

const overlayVar = { hidden: { opacity: 0 }, visible: { opacity: 1 } };
const modalVar  = {
  hidden:  { opacity: 0, scale: 0.93, y: 24 },
  visible: { opacity: 1, scale: 1,    y: 0,  transition: { duration: 0.38, ease: 'easeOut' } },
  exit:    { opacity: 0, scale: 0.95, y: 12, transition: { duration: 0.25 } },
};

const msgVar = {
  user:      { hidden: { opacity: 0, x: 20 }, visible: { opacity: 1, x: 0, transition: { duration: 0.35 } } },
  assistant: { hidden: { opacity: 0, x: -20}, visible: { opacity: 1, x: 0, transition: { duration: 0.35 } } },
};

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5 px-1">
      {[0, 1, 2].map((i) => (
        <motion.span
          key={i}
          className="w-1.5 h-1.5 rounded-full bg-indigo-400"
          animate={{ y: [0, -5, 0], opacity: [0.5, 1, 0.5] }}
          transition={{ repeat: Infinity, duration: 0.9, delay: i * 0.15, ease: 'easeInOut' }}
        />
      ))}
    </div>
  );
}

export default function ChatModal({ isOpen, onClose }: ChatModalProps) {
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);
  const [inputVal, setInputVal] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [statusIdx, setStatusIdx] = useState(0);
  const [expandedSrc, setExpandedSrc] = useState<number | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (isOpen) {
      setIsTyping(true);
      const t = setTimeout(() => setIsTyping(false), 1600);
      return () => clearTimeout(t);
    }
  }, [isOpen]);

  useEffect(() => {
    const interval = setInterval(() => {
      setStatusIdx((p) => (p + 1) % statusCycle.length);
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const sendMessage = () => {
    const text = inputVal.trim();
    if (!text) return;
    const userMsg: ChatMessage = { id: Date.now(), role: 'user', text };
    setMessages((prev) => [...prev, userMsg]);
    setInputVal('');
    setIsTyping(true);
    setTimeout(() => {
      setIsTyping(false);
      const aiMsg: ChatMessage = {
        id: Date.now() + 1,
        role: 'assistant',
        text: 'Based on current regulatory data, this pattern triggers a high-severity flag due to divergence between current policy timelines and the updated regulatory requirement. I recommend engaging the Legal and Loan Ops teams immediately.',
        source: 'RegIntel AI • Policy Engine',
        confidence: '88%',
      };
      setMessages((prev) => [...prev, aiMsg]);
    }, 2200);
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          variants={overlayVar}
          initial="hidden"
          animate="visible"
          exit="hidden"
        >
          <div className="absolute inset-0 bg-black/55 backdrop-blur-lg" onClick={onClose} />

          <motion.div
            className="relative w-full max-w-2xl glass-panel flex flex-col"
            style={{ maxHeight: '88vh' }}
            variants={modalVar}
          >
            {/* Header */}
            <div className="flex items-center justify-between p-5 border-b"
              style={{ borderColor: 'rgba(255,255,255,0.07)' }}>
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl flex items-center justify-center"
                  style={{ background: 'linear-gradient(135deg, #6366f1, #06b6d4)' }}>
                  <ShieldCheck size={17} className="text-white" />
                </div>
                <div>
                  <p className="text-[0.62rem] uppercase tracking-widest text-white/35">RegIntel AI</p>
                  <h2 className="text-base font-bold text-white leading-tight">Compliance Co-Pilot</h2>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="flex items-center gap-1.5 text-[0.65rem] text-cyan-400 font-semibold">
                  <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
                  LIVE
                </span>
                <button className="notif-btn" onClick={onClose}><X size={15} /></button>
              </div>
            </div>

            {/* Suggestions */}
            <div className="flex flex-wrap gap-2 px-5 pt-3 pb-1">
              {suggestions.map((s) => (
                <motion.button
                  key={s}
                  className="btn-ghost text-[0.72rem]"
                  style={{ padding: '0.35rem 0.85rem' }}
                  onClick={() => setInputVal(s)}
                  whileHover={{ scale: 1.04 }}
                  whileTap={{ scale: 0.96 }}
                >
                  <MessageCircle size={11} />
                  {s}
                </motion.button>
              ))}
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto px-5 py-3 space-y-3">
              {messages.map((msg) => (
                <motion.div
                  key={msg.id}
                  variants={msgVar[msg.role]}
                  initial="hidden"
                  animate="visible"
                  className={`rounded-2xl p-4 ${msg.role === 'assistant'
                    ? 'glass-panel-light'
                    : 'ml-8'
                  }`}
                  style={msg.role === 'user' ? {
                    background: 'rgba(99,102,241,0.12)',
                    border: '1px solid rgba(99,102,241,0.25)'
                  } : {}}
                >
                  {msg.title && (
                    <p className="text-[0.62rem] uppercase tracking-widest text-white/35 mb-1">{msg.title}</p>
                  )}
                  <p className="text-sm leading-relaxed text-white/80">{msg.text}</p>

                  {msg.highlight && (
                    <p className="mt-2 rounded-lg px-3 py-2 text-xs text-cyan-200 leading-relaxed"
                      style={{ background: 'rgba(6,182,212,0.08)', border: '1px solid rgba(6,182,212,0.15)' }}>
                      {msg.highlight}
                    </p>
                  )}

                  {(msg.source || msg.confidence) && (
                    <div className="mt-2.5 flex flex-wrap items-center gap-2">
                      {msg.source && (
                        <button
                          className="flex items-center gap-1 text-[0.65rem] text-white/40 hover:text-white/60 transition"
                          onClick={() => setExpandedSrc(expandedSrc === msg.id ? null : msg.id)}
                        >
                          <FileText size={11} />
                          {msg.source}
                          {expandedSrc === msg.id ? <ChevronUp size={10} /> : <ChevronDown size={10} />}
                        </button>
                      )}
                      {msg.confidence && (
                        <span className="flex items-center gap-1 text-[0.65rem] text-white/40">
                          <ShieldCheck size={11} />
                          Confidence: {msg.confidence}
                        </span>
                      )}
                    </div>
                  )}

                  <AnimatePresence>
                    {expandedSrc === msg.id && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3 }}
                        style={{ overflow: 'hidden' }}
                      >
                        <div className="mt-2 p-3 rounded-xl text-xs text-white/45 leading-relaxed"
                          style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)' }}>
                          Source extracted from RBI circular dated 10-Apr-2026, clause RBI-LM-021, Page 41.
                          Validated against ChromaDB citation store with 94% confidence. Hallucination guard: PASSED.
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.div>
              ))}

              {/* Typing indicator */}
              <AnimatePresence>
                {isTyping && (
                  <motion.div
                    className="glass-panel-light rounded-2xl p-4 flex items-center gap-3"
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 4 }}
                  >
                    <TypingIndicator />
                    <span className="text-xs text-white/35 animate-pulse">
                      {statusCycle[statusIdx]}
                    </span>
                  </motion.div>
                )}
              </AnimatePresence>

              <div ref={bottomRef} />
            </div>

            {/* Input */}
            <div className="p-4 border-t" style={{ borderColor: 'rgba(255,255,255,0.07)' }}>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={inputVal}
                  onChange={(e) => setInputVal(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
                  placeholder="Ask about any regulation, clause, or risk…"
                  className="flex-1 rounded-xl px-4 py-2.5 text-sm text-white/80 outline-none"
                  style={{
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.1)',
                  }}
                  onFocus={(e) => (e.target.style.borderColor = 'rgba(99,102,241,0.4)')}
                  onBlur={(e) => (e.target.style.borderColor = 'rgba(255,255,255,0.1)')}
                />
                <motion.button
                  className="btn-primary"
                  style={{ padding: '0.6rem 1rem' }}
                  onClick={sendMessage}
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                >
                  <Send size={14} />
                </motion.button>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
