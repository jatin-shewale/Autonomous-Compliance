import { motion } from 'framer-motion';
import { useState } from 'react';
import { BookOpen, Lightbulb, MessageSquare, ChevronDown, ChevronUp } from 'lucide-react';

const diffs = [
  {
    id: 'RBI-LM-021',
    title: 'Interest Rate Revision Notice',
    regulator: 'RBI',
    page: 41,
    date: '10 Apr 2026',
    risk: 'High' as const,
    before: 'Banks may adjust interest rate with 30 days notice after internal approvals have been completed by the relevant authority.',
    after: 'Banks must notify customers 45 days before interest rate revision and publish clause evidence with regulator approval reference.',
    added: ['must notify customers 45 days before', 'publish clause evidence', 'regulator approval reference'],
    removed: ['may adjust', '30 days notice'],
  },
  {
    id: 'SEBI-AIF-002',
    title: 'Alternative Investment Fund Disclosure',
    regulator: 'SEBI',
    page: 14,
    date: '09 Apr 2026',
    risk: 'Medium' as const,
    before: 'AIFs are required to submit quarterly reports to SEBI within 10 working days of quarter end.',
    after: 'AIFs must submit quarterly reports within 7 working days with detailed risk exposure data and stress test results.',
    added: ['7 working days', 'detailed risk exposure data', 'stress test results'],
    removed: ['10 working days'],
  },
];

const pageVar = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.45, ease: 'easeOut', staggerChildren: 0.1 } },
};

const itemVar = {
  hidden: { opacity: 0, y: 12 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: 'easeOut' } },
};

function HighlightText({ text, highlights, type }: {
  text: string;
  highlights: string[];
  type: 'added' | 'removed';
}) {
  let result: React.ReactNode = text;
  highlights.forEach((h) => {
    const parts = (result as string).split ? (result as string).split(h) : [result];
    if (typeof result === 'string') {
      result = result.split(h).flatMap((part, i, arr) =>
        i < arr.length - 1
          ? [
            part,
            <motion.mark
              key={h + i}
              className={type === 'added' ? 'diff-added' : 'diff-removed'}
              style={{ background: 'transparent', borderRadius: '3px', padding: '1px 3px' }}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 + i * 0.1 }}
            >
              {h}
            </motion.mark>
          ]
          : [part]
      );
    }
  });
  return <span>{result}</span>;
}

function DiffCard({ diff }: { diff: typeof diffs[number] }) {
  const [explainOpen, setExplainOpen] = useState(false);

  return (
    <motion.div className="glass-panel p-5 space-y-4" variants={itemVar}>
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-bold text-white/30 uppercase tracking-widest">{diff.regulator}</span>
            <span className="text-xs text-white/30">•</span>
            <span className="text-xs text-white/30">{diff.id}</span>
            <span className="text-xs text-white/30">•</span>
            <span className="text-xs text-white/30">Page {diff.page}</span>
            <span className="text-xs text-white/30">•</span>
            <span className="text-xs text-white/30">{diff.date}</span>
          </div>
          <h3 className="text-base font-bold text-white">{diff.title}</h3>
        </div>
        <div className="flex items-center gap-2">
          <span className={`risk-badge risk-badge-${diff.risk.toLowerCase()}`}>{diff.risk}</span>
          <motion.button
            className="btn-ghost"
            onClick={() => setExplainOpen((o) => !o)}
            whileHover={{ scale: 1.04 }}
            whileTap={{ scale: 0.96 }}
          >
            <Lightbulb size={12} />
            Explain Change
            {explainOpen ? <ChevronUp size={11} /> : <ChevronDown size={11} />}
          </motion.button>
        </div>
      </div>

      {/* Before / After grid */}
      <div className="grid md:grid-cols-2 gap-3">
        <motion.div
          className="rounded-2xl border border-white/06 p-4 space-y-2"
          style={{ background: 'rgba(244,63,94,0.05)', borderColor: 'rgba(244,63,94,0.18)' }}
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5 }}
        >
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-rose-500" />
            <p className="text-xs font-bold text-rose-400 uppercase tracking-wider">Before</p>
          </div>
          <p className="text-sm leading-relaxed text-white/65">
            <HighlightText text={diff.before} highlights={diff.removed} type="removed" />
          </p>
        </motion.div>

        <motion.div
          className="rounded-2xl border p-4 space-y-2"
          style={{ background: 'rgba(16,185,129,0.06)', borderColor: 'rgba(16,185,129,0.22)' }}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5 }}
        >
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-emerald-400" />
            <p className="text-xs font-bold text-emerald-400 uppercase tracking-wider">After</p>
          </div>
          <p className="text-sm leading-relaxed text-white/85">
            <HighlightText text={diff.after} highlights={diff.added} type="added" />
          </p>
        </motion.div>
      </div>

      {/* Explain section */}
      <motion.div
        initial={false}
        animate={{ height: explainOpen ? 'auto' : 0, opacity: explainOpen ? 1 : 0 }}
        transition={{ duration: 0.35, ease: 'easeInOut' }}
        style={{ overflow: 'hidden' }}
      >
        <div className="glass-panel-light p-4 space-y-2 mt-1">
          <div className="flex items-center gap-2 mb-2">
            <MessageSquare size={14} className="text-indigo-400" />
            <p className="text-xs font-bold text-indigo-300 uppercase tracking-wider">AI Explanation</p>
          </div>
          <p className="text-sm text-white/65 leading-relaxed">
            This change tightens the mandatory notice period from 30 to 45 days, removing discretionary language
            ("may") in favour of mandatory enforcement ("must"). The addition of public evidence publication
            requirements creates new operational and documentation obligations for the Loan Ops team.
          </p>
          <div className="flex gap-2 mt-3 flex-wrap">
            <span className="text-xs px-2.5 py-1 rounded-full" style={{ background: 'rgba(99,102,241,0.15)', color: '#a5b4fc' }}>
              Affected: Loans, Pricing
            </span>
            <span className="text-xs px-2.5 py-1 rounded-full" style={{ background: 'rgba(245,158,11,0.12)', color: '#fcd34d' }}>
              Timeline: 15 days to implement
            </span>
            <span className="text-xs px-2.5 py-1 rounded-full" style={{ background: 'rgba(244,63,94,0.12)', color: '#fda4af' }}>
              Penalty: ₹50L per breach
            </span>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}

export default function ChangeIntelligence() {
  return (
    <motion.div className="space-y-6" variants={pageVar} initial="hidden" animate="visible">
      <motion.div variants={itemVar} className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="page-heading">Change <span className="gradient-text">Intelligence</span></h2>
          <p className="page-sub">Side-by-side clause comparison with AI-powered explanation</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-white/40 font-medium">Showing 2 of 7 changes</span>
          <button className="btn-primary text-xs">
            <BookOpen size={12} />
            View All
          </button>
        </div>
      </motion.div>

      {diffs.map((diff) => (
        <DiffCard key={diff.id} diff={diff} />
      ))}
    </motion.div>
  );
}
