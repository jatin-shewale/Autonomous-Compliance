import { motion } from 'framer-motion';
import { useState } from 'react';
import ChatModal from './ChatModal';
import { MessageSquare, ShieldCheck, Zap, Brain } from 'lucide-react';

const pageVar = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.1 } },
};

const itemVar = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.45, ease: 'easeOut' } },
};

const capabilities = [
  { icon: ShieldCheck, label: 'Clause-level Q&A',      desc: 'Ask about specific RBI, SEBI, or MCA clauses and get instant, cited answers.' },
  { icon: Zap,         label: 'Impact Explanation',    desc: 'Understand how any regulatory change affects your products, policies, and financials.' },
  { icon: Brain,       label: 'Draft Generation',      desc: 'Generate CEO briefs, technical memos, and compliance checklists in seconds.' },
  { icon: MessageSquare, label: 'Audit Support',       desc: 'Retrieve historical change context, decision rationale, and evidence trails.' },
];

export default function ChatbotPage() {
  const [chatOpen, setChatOpen] = useState(false);

  return (
    <motion.div className="space-y-6" variants={pageVar} initial="hidden" animate="visible">
      <motion.div variants={itemVar}>
        <h2 className="page-heading">AI <span className="gradient-text">Co-Pilot</span></h2>
        <p className="page-sub">Your always-on compliance intelligence assistant — powered by LangChain + ChromaDB</p>
      </motion.div>

      <motion.div variants={itemVar} className="glass-panel p-8 text-center space-y-5">
        <motion.div
          className="w-20 h-20 rounded-3xl mx-auto flex items-center justify-center"
          style={{ background: 'linear-gradient(135deg, #6366f1, #06b6d4)' }}
          animate={{ boxShadow: ['0 0 30px rgba(99,102,241,0.4)', '0 0 60px rgba(6,182,212,0.4)', '0 0 30px rgba(99,102,241,0.4)'] }}
          transition={{ repeat: Infinity, duration: 3, ease: 'easeInOut' }}
        >
          <ShieldCheck size={36} className="text-white" />
        </motion.div>
        <div>
          <h3 className="text-2xl font-bold text-white">RegIntel Compliance Co-Pilot</h3>
          <p className="text-sm text-white/50 mt-1 max-w-md mx-auto leading-relaxed">
            Ask anything about regulatory changes, financial impacts, or compliance obligations.
            Backed by real citations and hallucination-guarded AI.
          </p>
        </div>
        <motion.button
          className="hero-cta mx-auto"
          style={{ fontSize: '0.95rem', padding: '0.85rem 2rem' }}
          onClick={() => setChatOpen(true)}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.96 }}
        >
          <MessageSquare size={17} />
          Open AI Chat
        </motion.button>
      </motion.div>

      <div className="grid sm:grid-cols-2 gap-4">
        {capabilities.map(({ icon: Icon, label, desc }) => (
          <motion.div
            key={label}
            className="glass-panel-light p-5 space-y-2 hover-glow"
            variants={itemVar}
            whileHover={{ y: -3 }}
          >
            <div className="w-9 h-9 rounded-xl flex items-center justify-center mb-3"
              style={{ background: 'rgba(99,102,241,0.12)', border: '1px solid rgba(99,102,241,0.2)' }}>
              <Icon size={17} className="text-indigo-400" />
            </div>
            <h4 className="text-sm font-bold text-white/85">{label}</h4>
            <p className="text-xs text-white/45 leading-relaxed">{desc}</p>
          </motion.div>
        ))}
      </div>

      <ChatModal isOpen={chatOpen} onClose={() => setChatOpen(false)} />
    </motion.div>
  );
}
