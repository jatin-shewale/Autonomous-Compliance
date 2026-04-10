import { motion, AnimatePresence } from 'framer-motion';
import { useState } from 'react';
import { Download, FileText, CheckSquare, BarChart2, X, ExternalLink } from 'lucide-react';

type TabKey = 'CEO Summary' | 'Technical Report' | 'Checklist';

const tabs: { key: TabKey; icon: React.ElementType }[] = [
  { key: 'CEO Summary',       icon: BarChart2 },
  { key: 'Technical Report',  icon: FileText },
  { key: 'Checklist',         icon: CheckSquare },
];

const reportData: Record<TabKey, {
  header: string;
  intro: string;
  bullets: string[];
  highlight: string;
  stats?: { label: string; value: string }[];
}> = {
  'CEO Summary': {
    header: 'Executive Intelligence Brief',
    intro: 'High-priority RBI pricing update with financial exposure, leadership actions, and board readiness summary.',
    bullets: [
      'Clause RBI-LM-021 mandates 45-day customer notice before any rate revision (up from 30 days).',
      'Assign charter owners: Product, Pricing, and Legal must coordinate within 10 business days.',
      'Estimated monthly exposure: ₹26L if pricing automation is not synchronized.',
      'Board communication required by Apr 25, 2026 per internal governance charter.',
    ],
    highlight: 'Penalty avoided: ₹50 Lacs per notification window breach.',
    stats: [
      { label: 'Compliance Score', value: '84%' },
      { label: 'High Risk Items', value: '4' },
      { label: 'Pending Actions', value: '12' },
      { label: 'Days to Board', value: '15' },
    ],
  },
  'Technical Report': {
    header: 'Clause Log + Validation Evidence',
    intro: 'Includes full before/after diff, clause IDs, source PDF references, similarity scores, and hallucination guard audit.',
    bullets: [
      'Extracted from RBI circular dated 10-Apr-2026, clause RBI-LM-021, Page 41.',
      'Diff engine records sentence-level adds/removes with 94% confidence score.',
      'Impact log maps: RBI-LM-021 → Loans → Pricing automation workflow.',
      'ChromaDB citations verified; hallucination guard passed all 3 assertion tests.',
    ],
    highlight: 'Auto-generated summary validated against ChromaDB citations (94% confidence).',
    stats: [
      { label: 'Clauses Analyzed', value: '147' },
      { label: 'Changes Detected', value: '7' },
      { label: 'AI Confidence', value: '94%' },
      { label: 'Sources Cited', value: '23' },
    ],
  },
  Checklist: {
    header: 'Operational Action Checklist',
    intro: 'Actionable task list for compliance, audit, legal, and drafting teams with timestamps and owners.',
    bullets: [
      '☐ Update loan interest revision policy and notify all customers (Owner: Loan Ops — Due: Apr 20).',
      '☐ Generate CEO brief + technical memo for the next board slot (Owner: Strategy — Due: Apr 22).',
      '☐ Validate all policy drafts through the Hallucination Guard agent (Owner: Tech — Due: Apr 18).',
      '☐ File RBI-LM-021 compliance acknowledgement within 7 days (Owner: Legal — Due: Apr 17).',
    ],
    highlight: 'All tasks timestamped and stored permanently in the audit trail.',
    stats: [
      { label: 'Total Tasks', value: '28' },
      { label: 'Completed', value: '16' },
      { label: 'Overdue', value: '2' },
      { label: 'On Track', value: '10' },
    ],
  },
};

interface ReportModalProps {
  tab: TabKey;
  onClose: () => void;
}

function ReportModal({ tab, onClose }: ReportModalProps) {
  const data = reportData[tab];
  return (
    <motion.div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <div className="absolute inset-0 bg-black/50 backdrop-blur-md" onClick={onClose} />
      <motion.div
        className="relative glass-panel w-full max-w-2xl p-6 space-y-5"
        initial={{ scale: 0.93, y: 20, opacity: 0 }}
        animate={{ scale: 1, y: 0, opacity: 1 }}
        exit={{ scale: 0.95, y: 10, opacity: 0 }}
        transition={{ duration: 0.35, ease: 'easeOut' }}
      >
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs uppercase tracking-widest text-white/35 mb-1">{tab}</p>
            <h3 className="text-xl font-bold text-white">{data.header}</h3>
          </div>
          <button className="notif-btn" onClick={onClose}><X size={15} /></button>
        </div>
        <p className="text-sm text-white/55 leading-relaxed">{data.intro}</p>
        <div className="space-y-2">
          {data.bullets.map((b) => (
            <div key={b} className="flex gap-2.5 text-sm text-white/70">
              <span className="text-indigo-400 flex-shrink-0 mt-0.5">→</span>
              <span>{b}</span>
            </div>
          ))}
        </div>
        <div className="glass-panel-light p-3 rounded-xl">
          <p className="text-xs font-semibold text-emerald-300">{data.highlight}</p>
        </div>
        <div className="flex justify-end gap-2">
          <motion.button className="btn-secondary text-xs" whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.97 }}>
            <ExternalLink size={12} /> Share
          </motion.button>
          <motion.button className="btn-primary text-xs" whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.97 }}>
            <Download size={12} /> Download PDF
          </motion.button>
        </div>
      </motion.div>
    </motion.div>
  );
}

const pageVar = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.09 } },
};

const itemVar = {
  hidden: { opacity: 0, y: 14 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.42, ease: 'easeOut' } },
};

export default function Reports() {
  const [activeTab, setActiveTab] = useState<TabKey>('CEO Summary');
  const [modalOpen, setModalOpen] = useState(false);
  const data = reportData[activeTab];

  return (
    <motion.div className="space-y-6" variants={pageVar} initial="hidden" animate="visible">
      <motion.div variants={itemVar} className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="page-heading">Compliance <span className="gradient-text">Reports</span></h2>
          <p className="page-sub">AI-generated executive summaries, technical logs, and checklists</p>
        </div>
        <motion.button
          className="btn-primary"
          whileHover={{ scale: 1.04 }}
          whileTap={{ scale: 0.96 }}
        >
          <Download size={14} />
          Export All
        </motion.button>
      </motion.div>

      {/* Tab bar */}
      <motion.div variants={itemVar}>
        <div className="tab-bar">
          {tabs.map(({ key, icon: Icon }) => (
            <motion.button
              key={key}
              className={`tab-btn ${activeTab === key ? 'active' : ''}`}
              onClick={() => setActiveTab(key)}
              whileHover={{ scale: 1.03 }}
              whileTap={{ scale: 0.96 }}
            >
              <Icon size={13} className="inline mr-1.5" />
              {key}
            </motion.button>
          ))}
        </div>
      </motion.div>

      <AnimatePresence mode="wait">
        <motion.div
          key={activeTab}
          className="glass-panel p-6 space-y-5"
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.35, ease: 'easeInOut' }}
        >
          {/* Stats row */}
          {data.stats && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {data.stats.map(({ label, value }) => (
                <div key={label} className="glass-panel-light p-3 text-center">
                  <div className="text-2xl font-extrabold text-white">{value}</div>
                  <div className="text-xs text-white/40 mt-0.5">{label}</div>
                </div>
              ))}
            </div>
          )}

          <div>
            <p className="text-xs uppercase tracking-widest text-white/30 mb-1">{activeTab}</p>
            <h3 className="text-lg font-bold text-white">{data.header}</h3>
            <p className="text-sm text-white/50 mt-1 leading-relaxed">{data.intro}</p>
          </div>

          <div className="space-y-2.5">
            {data.bullets.map((b, i) => (
              <motion.div
                key={i}
                className="flex gap-3 text-sm text-white/70 py-1"
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.07 }}
              >
                <span className="text-indigo-400 flex-shrink-0 mt-0.5 font-bold">→</span>
                <span>{b}</span>
              </motion.div>
            ))}
          </div>

          <div className="glass-panel-light p-4 rounded-xl border-l-4 border-emerald-500">
            <p className="text-sm font-semibold text-emerald-300">{data.highlight}</p>
          </div>

          <div className="flex flex-wrap gap-2 pt-1">
            <motion.button
              className="btn-primary text-xs"
              onClick={() => setModalOpen(true)}
              whileHover={{ scale: 1.04 }}
              whileTap={{ scale: 0.96 }}
            >
              <Download size={12} />
              Download {activeTab}
            </motion.button>
            <motion.button
              className="btn-secondary text-xs"
              whileHover={{ scale: 1.04 }}
              whileTap={{ scale: 0.96 }}
            >
              <ExternalLink size={12} />
              Full Report
            </motion.button>
          </div>
        </motion.div>
      </AnimatePresence>

      <AnimatePresence>
        {modalOpen && <ReportModal tab={activeTab} onClose={() => setModalOpen(false)} />}
      </AnimatePresence>
    </motion.div>
  );
}
