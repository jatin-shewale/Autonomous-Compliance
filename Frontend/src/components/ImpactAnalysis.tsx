import { motion } from 'framer-motion';
import { CreditCard, Users, Wallet, ArrowRight, TrendingDown } from 'lucide-react';

const modules = [
  {
    title: 'Loans',
    regulator: 'RBI',
    clause: 'RBI-LM-021',
    impact: '₹26L/month',
    impactColor: '#f43f5e',
    icon: CreditCard,
    color: '#f43f5e',
    bg: 'rgba(244,63,94,0.08)',
    border: 'rgba(244,63,94,0.2)',
    risk: 'High',
    detail: 'Pricing automation refresh + 45-day notice enforcement + Customer notification workflows',
    tasks: ['Update loan interest policy', 'Notify customers', 'Audit pricing engine'],
  },
  {
    title: 'KYC',
    regulator: 'SEBI',
    clause: 'SEBI-AIF-002',
    impact: 'SLA Extended',
    impactColor: '#f59e0b',
    icon: Users,
    color: '#f59e0b',
    bg: 'rgba(245,158,11,0.08)',
    border: 'rgba(245,158,11,0.2)',
    risk: 'Medium',
    detail: 'Extended verification timelines and automated reminder workflows for AIF onboarding',
    tasks: ['Revise SLA agreements', 'Add reminder automation', 'Update compliance docs'],
  },
  {
    title: 'Payments',
    regulator: 'MCA',
    clause: 'MCA-FIN-018',
    impact: 'Monitoring',
    impactColor: '#818cf8',
    icon: Wallet,
    color: '#818cf8',
    bg: 'rgba(99,102,241,0.08)',
    border: 'rgba(99,102,241,0.2)',
    risk: 'Low',
    detail: 'Notify NOSTRO and treasury desks for upcoming policy shifts in international payments',
    tasks: ['Alert NOSTRO team', 'Update treasury policy', 'Prepare contingency plan'],
  },
];

const mappings = [
  { reg: 'RBI Circular Apr-2026', arrow: ['Loans', 'Deposits', 'Interest Rate Engine'] },
  { reg: 'SEBI AIF Norms Q2',     arrow: ['KYC', 'AIF Onboarding', 'Risk Reporting'] },
  { reg: 'MCA Filings Reminder',  arrow: ['Payments', 'Treasury', 'NOSTRO'] },
];

const pageVar = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.1 } },
};

const itemVar = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.45, ease: 'easeOut' } },
};

export default function ImpactAnalysis() {
  return (
    <motion.div className="space-y-6" variants={pageVar} initial="hidden" animate="visible">
      <motion.div variants={itemVar}>
        <h2 className="page-heading">Impact <span className="gradient-text">Analysis</span></h2>
        <p className="page-sub">Regulation → Products → Policies mapping with financial impact</p>
      </motion.div>

      {/* Regulation mapping */}
      <motion.div className="glass-panel p-5 space-y-4" variants={itemVar}>
        <p className="text-xs uppercase tracking-widest text-white/35 mb-3">Regulation → Product Mapping</p>
        {mappings.map(({ reg, arrow }) => (
          <motion.div
            key={reg}
            className="flex flex-wrap items-center gap-2"
            whileHover={{ x: 3 }}
          >
            <div className="glass-panel-light px-3 py-2 text-xs font-semibold text-indigo-300 flex-shrink-0">
              {reg}
            </div>
            <ArrowRight size={14} className="text-white/20 flex-shrink-0" />
            {arrow.map((a) => (
              <span key={a} className="text-xs px-2.5 py-1 rounded-full font-medium"
                style={{ background: 'rgba(255,255,255,0.06)', color: 'rgba(255,255,255,0.6)' }}>
                {a}
              </span>
            ))}
          </motion.div>
        ))}
      </motion.div>

      {/* Affected modules */}
      <div className="grid md:grid-cols-3 gap-4">
        {modules.map((mod, i) => {
          const Icon = mod.icon;
          return (
            <motion.div
              key={mod.title}
              className="glass-panel p-5 space-y-4 hover-glow"
              variants={itemVar}
              transition={{ delay: i * 0.08 }}
              whileHover={{ scale: 1.02 }}
            >
              <div className="flex items-start justify-between">
                <div className="w-10 h-10 rounded-xl flex items-center justify-center"
                  style={{ background: mod.bg, border: `1px solid ${mod.border}` }}>
                  <Icon size={18} style={{ color: mod.color }} />
                </div>
                <span className={`risk-badge risk-badge-${mod.risk.toLowerCase()}`}>{mod.risk}</span>
              </div>

              <div>
                <div className="flex items-baseline gap-2">
                  <h3 className="text-xl font-extrabold text-white">{mod.title}</h3>
                  <span className="text-xs text-white/35 font-medium">{mod.regulator}</span>
                </div>
                <p className="text-xs text-white/40 mt-0.5">{mod.clause}</p>
              </div>

              <div className="text-lg font-bold" style={{ color: mod.impactColor }}>
                <TrendingDown size={16} className="inline mr-1" />
                {mod.impact}
              </div>

              <p className="text-xs text-white/55 leading-relaxed">{mod.detail}</p>

              <div className="space-y-1.5 pt-1 border-t border-white/06">
                {mod.tasks.map((t) => (
                  <div key={t} className="flex items-center gap-2 text-xs text-white/45">
                    <div className="w-1.5 h-1.5 rounded-full" style={{ background: mod.color, opacity: 0.6 }} />
                    {t}
                  </div>
                ))}
              </div>
            </motion.div>
          );
        })}
      </div>

      {/* Summary panel */}
      <motion.div className="glass-panel p-5" variants={itemVar}>
        <p className="text-xs uppercase tracking-widest text-white/35 mb-3">Collateral Risk Drill-down</p>
        <div className="grid sm:grid-cols-3 gap-4 text-sm text-white/55">
          <p>Clause RBI-LM-021 maps to loans, pricing, and customer notification workflows via the impact engine.</p>
          <p>Risk scoring blends LangChain + ChromaDB context for explainable, citation-backed outputs.</p>
          <p>SEBI AIF norms trigger medium severity when KYC SLA and reporting timelines diverge from new requirements.</p>
        </div>
      </motion.div>
    </motion.div>
  );
}
