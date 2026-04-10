import { motion } from 'framer-motion';
import {
  ShieldCheck, ArrowRight, Radio, TrendingUp, Zap, FileText, Lock
} from 'lucide-react';
import { useUIStore } from '../stores/useUIStore';

const highlights = [
  { icon: ShieldCheck, label: 'RBI Monitoring',  desc: 'Real-time circular tracking' },
  { icon: TrendingUp,  label: 'SEBI Analytics',  desc: 'Market regulation insights' },
  { icon: FileText,    label: 'MCA Filings',      desc: 'Automated change detection' },
  { icon: Zap,         label: 'AI Impact Engine', desc: 'Clause-level analysis' },
  { icon: Lock,        label: 'Audit Trail',      desc: 'Full compliance history' },
];

const tickerText = [
  '🔴 RBI Circular 2026-04-10 detected — interest rate clause updated',
  '🟡 SEBI valuation norms revised — 6 products affected',
  '🟢 MCA filing reminder — 3 forms due in 14 days',
  '🔴 RBI-LM-021 mandates 45-day notice period',
  '🟡 SEBI AIFs — new risk disclosure requirements',
].join('   •   ');

const containerVar = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.08 } },
};

const itemVar = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.5, ease: 'easeOut' } },
};

export default function LandingPage() {
  const setActivePage = useUIStore((s) => s.setActivePage);

  return (
    <div className="landing-wrap">
      <motion.div
        className="hero-card"
        initial={{ opacity: 0, scale: 0.96, y: 28 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
      >
        <motion.div
          className="flex flex-col items-center"
          style={{ gap: 'clamp(1.25rem, 3vh, 2.25rem)' }}
          variants={containerVar}
          initial="hidden"
          animate="visible"
        >
          {/* Badge */}
          <motion.div variants={itemVar}>
            <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-semibold"
              style={{
                background: 'rgba(99,102,241,0.12)',
                border: '1px solid rgba(99,102,241,0.3)',
                color: '#a5b4fc',
              }}>
              <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse" />
              AI-Powered Compliance Intelligence &nbsp;•&nbsp; Enterprise Edition
            </div>
          </motion.div>

          {/* Headline */}
          <motion.h1 className="hero-headline" variants={itemVar}>
            Track. Understand. Act.
            <br />
            <em>Compliance in 24 Hours.</em>
          </motion.h1>

          {/* Subtext */}
          <motion.p
            variants={itemVar}
            style={{
              fontSize: 'clamp(0.88rem, 1.8vw, 1.05rem)',
              color: 'rgba(255,255,255,0.55)',
              maxWidth: '54ch',
              lineHeight: 1.75,
              margin: 0,
            }}
          >
            RegIntel AI monitors RBI, SEBI &amp; MCA updates, detects clause-level changes,
            maps financial impact, and delivers actionable intelligence — before your competitors react.
          </motion.p>

          {/* Live ticker */}
          <motion.div variants={itemVar} style={{ width: '100%', overflow: 'hidden' }}>
            <div className="ticker-wrap mx-auto" style={{ maxWidth: '640px' }}>
              <Radio size={13} className="text-cyan-400 flex-shrink-0 animate-pulse" />
              <div style={{ overflow: 'hidden', flex: 1 }}>
                <span className="ticker-content">
                  {tickerText}&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{tickerText}
                </span>
              </div>
            </div>
          </motion.div>

          {/* CTA group */}
          <motion.div
            className="flex flex-wrap items-center justify-center"
            style={{ gap: '0.75rem' }}
            variants={itemVar}
          >
            <button className="hero-cta" onClick={() => setActivePage('dashboard')}>
              Enter Dashboard
              <ArrowRight size={18} />
            </button>
            <motion.button
              className="btn-secondary"
              style={{ padding: '0.85rem 1.75rem', fontSize: '0.92rem' }}
              whileHover={{ scale: 1.03 }}
              whileTap={{ scale: 0.97 }}
            >
              Watch Demo
            </motion.button>
          </motion.div>

          {/* Feature highlights */}
          <motion.div
            className="grid w-full"
            style={{
              gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))',
              gap: '0.75rem',
            }}
            variants={itemVar}
          >
            {highlights.map(({ icon: Icon, label, desc }) => (
              <motion.div
                key={label}
                className="glass-panel-light text-center hover-glow cursor-default"
                style={{ padding: 'clamp(0.65rem, 1.5vw, 0.9rem)' }}
                whileHover={{ y: -3 }}
              >
                <Icon size={17} className="mx-auto text-indigo-400" style={{ marginBottom: '0.4rem' }} />
                <div className="text-xs font-semibold text-white/80">{label}</div>
                <div style={{ fontSize: '0.62rem', color: 'rgba(255,255,255,0.38)', marginTop: '2px' }}>{desc}</div>
              </motion.div>
            ))}
          </motion.div>

          {/* Trust row */}
          <motion.div
            className="flex flex-wrap items-center justify-center"
            style={{ gap: '1.5rem' }}
            variants={itemVar}
          >
            {['SOC 2 Type II', 'ISO 27001', 'RBI Compliant', 'SEBI Registered'].map((trust) => (
              <span key={trust} style={{ fontSize: '0.7rem', color: 'rgba(255,255,255,0.22)', fontWeight: 500, letterSpacing: '0.1em', textTransform: 'uppercase' }}>
                {trust}
              </span>
            ))}
          </motion.div>
        </motion.div>
      </motion.div>
    </div>
  );
}
