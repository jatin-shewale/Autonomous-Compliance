import { motion, useInView } from 'framer-motion';
import { useRef } from 'react';
import { CheckCircle2, FileText, Bot, User, AlertTriangle, Download } from 'lucide-react';

const auditEvents = [
  {
    timestamp: '2026-04-10 05:05',
    change: 'RBI interest rate clause revised (RBI-LM-021)',
    action: 'CEO brief + draft policy delivered to Loan Ops team',
    owner: 'Compliance Bot',
    type: 'high' as const,
    icon: AlertTriangle,
  },
  {
    timestamp: '2026-04-09 18:41',
    change: 'SEBI AIF valuation circular detected',
    action: 'Email notification dispatched to KYC team leads',
    owner: 'RegScraper Agent',
    type: 'medium' as const,
    icon: Bot,
  },
  {
    timestamp: '2026-04-09 14:02',
    change: 'MCA filings comparison completed',
    action: 'Compliance checklist updated, 3 new action items added',
    owner: 'Policy Engine',
    type: 'low' as const,
    icon: FileText,
  },
  {
    timestamp: '2026-04-08 21:30',
    change: 'RBI digital lending framework sync',
    action: 'Technical report generated and archived',
    owner: 'Compliance Bot',
    type: 'high' as const,
    icon: AlertTriangle,
  },
  {
    timestamp: '2026-04-08 11:15',
    change: 'SEBI AIF stress testing norms update',
    action: 'Draft forwarded to Risk committee for review',
    owner: 'RegScraper Agent',
    type: 'medium' as const,
    icon: Bot,
  },
  {
    timestamp: '2026-04-07 09:00',
    change: 'Quarterly compliance score computed',
    action: 'Board-ready PDF report exported and shared',
    owner: 'Analytics Engine',
    type: 'low' as const,
    icon: CheckCircle2,
  },
];

const typeColors = {
  high: { color: '#fda4af', dot: '#f43f5e', bg: 'rgba(244,63,94,0.12)' },
  medium: { color: '#fcd34d', dot: '#f59e0b', bg: 'rgba(245,158,11,0.12)' },
  low: { color: '#6ee7b7', dot: '#10b981', bg: 'rgba(16,185,129,0.12)' },
};

function TimelineRow({ event, index }: { event: typeof auditEvents[number]; index: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: '-60px' });
  const tc = typeColors[event.type];
  const Icon = event.icon;

  return (
    <motion.div
      ref={ref}
      className="timeline-item pl-10"
      initial={{ opacity: 0, y: 20 }}
      animate={inView ? { opacity: 1, y: 0 } : {}}
      transition={{ duration: 0.45, delay: index * 0.07, ease: 'easeOut' }}
    >
      {/* dot */}
      <div
        className="absolute left-4 top-5 w-2.5 h-2.5 rounded-full z-10"
        style={{ background: tc.dot, boxShadow: `0 0 8px ${tc.dot}` }}
      />
      <div className="glass-panel-light p-4 flex-1 hover-glow">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <div className="w-6 h-6 rounded-lg flex items-center justify-center"
                style={{ background: tc.bg }}>
                <Icon size={12} style={{ color: tc.color }} />
              </div>
              <span className="text-[0.65rem] text-white/35 tabular-nums font-medium">{event.timestamp}</span>
              <span className={`risk-badge risk-badge-${event.type}`} style={{ fontSize: '0.58rem' }}>
                {event.type}
              </span>
            </div>
            <p className="text-sm font-semibold text-white/80">{event.change}</p>
            <p className="text-xs text-white/45 mt-0.5">{event.action}</p>
          </div>
          <span className="text-xs text-white/30 font-medium flex-shrink-0">{event.owner}</span>
        </div>
      </div>
    </motion.div>
  );
}

const pageVar = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.08 } },
};

const itemVar = {
  hidden: { opacity: 0, y: 14 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

export default function AuditTrail() {
  return (
    <motion.div className="space-y-6" variants={pageVar} initial="hidden" animate="visible">
      <motion.div variants={itemVar} className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="page-heading">Audit <span className="gradient-text">Trail</span></h2>
          <p className="page-sub">Complete history of regulatory changes, actions taken, and timestamps</p>
        </div>
        <motion.button
          className="btn-secondary text-xs"
          whileHover={{ scale: 1.04 }}
          whileTap={{ scale: 0.96 }}
        >
          <Download size={12} />
          Export CSV
        </motion.button>
      </motion.div>

      {/* Summary stats */}
      <motion.div className="grid grid-cols-2 sm:grid-cols-4 gap-3" variants={itemVar}>
        {[
          { label: 'Total Events', value: '6', color: '#818cf8' },
          { label: 'High Priority', value: '2', color: '#f43f5e' },
          { label: 'Medium', value: '2', color: '#f59e0b' },
          { label: 'Low', value: '2', color: '#10b981' },
        ].map(({ label, value, color }) => (
          <div key={label} className="glass-panel-light p-3 text-center hover-glow">
            <div className="text-2xl font-extrabold" style={{ color }}>{value}</div>
            <div className="text-xs text-white/40 mt-0.5">{label}</div>
          </div>
        ))}
      </motion.div>

      {/* Table view */}
      <motion.div className="glass-panel p-5 overflow-x-auto hidden md:block" variants={itemVar}>
        <p className="text-xs uppercase tracking-widest text-white/30 mb-3">Audit Log Table</p>
        <table className="data-table">
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Change Detected</th>
              <th>Action Taken</th>
              <th>Owner</th>
              <th>Risk</th>
            </tr>
          </thead>
          <tbody>
            {auditEvents.map((e, i) => (
              <motion.tr
                key={i}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: i * 0.07 }}
              >
                <td className="font-mono text-[0.75rem] text-white/35">{e.timestamp}</td>
                <td className="max-w-xs">{e.change}</td>
                <td className="text-white/55">{e.action}</td>
                <td className="text-white/45">{e.owner}</td>
                <td>
                  <span className={`risk-badge risk-badge-${e.type}`}>{e.type}</span>
                </td>
              </motion.tr>
            ))}
          </tbody>
        </table>
      </motion.div>

      {/* Vertical timeline (mobile + supplementary) */}
      <motion.div className="glass-panel p-5" variants={itemVar}>
        <p className="text-xs uppercase tracking-widest text-white/30 mb-4">Timeline View</p>
        <div className="relative space-y-0">
          <div className="timeline-line" />
          {auditEvents.map((event, i) => (
            <TimelineRow key={i} event={event} index={i} />
          ))}
        </div>
      </motion.div>
    </motion.div>
  );
}
