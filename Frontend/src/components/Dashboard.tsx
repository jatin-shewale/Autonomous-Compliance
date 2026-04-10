import { motion } from 'framer-motion';
import {
  AlertTriangle, Clock, TrendingUp, FileText,
  ArrowUpRight, CheckCircle2, Activity
} from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid, Area, AreaChart
} from 'recharts';

const riskCards = [
  {
    label: 'High Risk',
    value: '04',
    delta: '+2 today',
    desc: 'Immediate actions required',
    cls: 'risk-card-high pulse-high',
    color: '#f43f5e',
    icon: AlertTriangle,
    bg: 'rgba(244,63,94,0.08)',
  },
  {
    label: 'Medium Risk',
    value: '12',
    delta: '+1 today',
    desc: 'Policy drafts in review',
    cls: 'risk-card-medium',
    color: '#f59e0b',
    icon: Clock,
    bg: 'rgba(245,158,11,0.08)',
  },
  {
    label: 'Low Risk',
    value: '32',
    delta: 'Stable',
    desc: 'Monitoring in progress',
    cls: 'risk-card-low',
    color: '#10b981',
    icon: CheckCircle2,
    bg: 'rgba(16,185,129,0.08)',
  },
  {
    label: 'Compliance Score',
    value: '84%',
    delta: '+3pts',
    desc: 'Up from last week',
    cls: '',
    color: '#818cf8',
    icon: TrendingUp,
    bg: 'rgba(99,102,241,0.08)',
    border: '1px solid rgba(99,102,241,0.2)',
  }
];

const complianceData = [
  { day: 'Mon', score: 72, alerts: 5 },
  { day: 'Tue', score: 77, alerts: 4 },
  { day: 'Wed', score: 64, alerts: 8 },
  { day: 'Thu', score: 81, alerts: 3 },
  { day: 'Fri', score: 68, alerts: 6 },
  { day: 'Sat', score: 74, alerts: 4 },
  { day: 'Sun', score: 84, alerts: 2 },
];

const updates = [
  { time: '05:05 UTC', title: 'RBI interest rate clause revised', regulator: 'RBI', risk: 'High' as const },
  { time: '04:52 UTC', title: 'SEBI valuation norms clarified', regulator: 'SEBI', risk: 'Medium' as const },
  { time: '03:30 UTC', title: 'MCA audit committee alert', regulator: 'MCA', risk: 'Low' as const },
  { time: '02:11 UTC', title: 'RBI digital lending framework updated', regulator: 'RBI', risk: 'High' as const },
  { time: '01:48 UTC', title: 'SEBI AIF circular issued', regulator: 'SEBI', risk: 'Medium' as const },
];

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="glass-panel p-3 text-xs" style={{ minWidth: 120 }}>
      <div className="font-semibold text-white mb-1">{label}</div>
      <div className="text-indigo-300">Score: {payload[0]?.value}%</div>
    </div>
  );
};

const pageVar = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { duration: 0.4, staggerChildren: 0.08 } },
};

const cardVar = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.45, ease: 'easeOut' } },
};

const quickActions = [
  { label: 'View CEO Report', icon: FileText, color: '#818cf8' },
  { label: 'Generate Draft',  icon: FileText, color: '#06b6d4' },
  { label: 'View Timeline',   icon: Activity, color: '#f59e0b' },
  { label: 'Export PDF',      icon: ArrowUpRight, color: '#10b981' },
];

export default function Dashboard() {
  return (
    <motion.div
      className="space-y-6"
      variants={pageVar}
      initial="hidden"
      animate="visible"
    >
      {/* Page header */}
      <motion.div variants={cardVar} className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="page-heading">Compliance <span className="gradient-text">Overview</span></h2>
          <p className="page-sub">Live regulatory intelligence — updated 2 minutes ago</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {quickActions.map(({ label, icon: Icon, color }) => (
            <motion.button
              key={label}
              className="btn-secondary text-xs"
              style={{ gap: '0.4rem' }}
              whileHover={{ scale: 1.04 }}
              whileTap={{ scale: 0.96 }}
            >
              <Icon size={13} style={{ color }} />
              {label}
            </motion.button>
          ))}
        </div>
      </motion.div>

      {/* Risk summary cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {riskCards.map((card, i) => {
          const Icon = card.icon;
          return (
            <motion.div
              key={card.label}
              className={`risk-card ${card.cls}`}
              style={{ border: card.border }}
              variants={cardVar}
              custom={i * 0.1}
              whileHover={{ scale: 1.03, y: -4 }}
            >
              <div className="flex items-start justify-between mb-3">
                <div className="w-9 h-9 rounded-xl flex items-center justify-center"
                  style={{ background: card.bg }}>
                  <Icon size={18} style={{ color: card.color }} />
                </div>
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full"
                  style={{ background: `${card.color}20`, color: card.color }}>
                  {card.delta}
                </span>
              </div>
              <div className="text-3xl font-extrabold tracking-tight" style={{ color: card.color }}>
                {card.value}
              </div>
              <div className="text-sm font-semibold text-white/80 mt-1">{card.label}</div>
              <div className="text-xs text-white/40 mt-0.5">{card.desc}</div>
            </motion.div>
          );
        })}
      </div>

      {/* Chart + Feed row */}
      <div className="grid lg:grid-cols-[1.6fr_1fr] gap-4">
        {/* Compliance trend chart */}
        <motion.div className="glass-panel p-5" variants={cardVar}>
          <div className="flex items-center justify-between mb-4">
            <div>
              <p className="text-xs uppercase tracking-widest text-white/40 mb-0.5">7-Day Trend</p>
              <h3 className="text-base font-bold text-white">Compliance Score</h3>
            </div>
            <span className="text-indigo-300 text-sm font-bold">↑ 84%</span>
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={complianceData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="day" tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 11 }} axisLine={false} tickLine={false} domain={[50, 100]} />
              <Tooltip content={<CustomTooltip />} />
              <Area
                type="monotone"
                dataKey="score"
                stroke="#6366f1"
                strokeWidth={2.5}
                fill="url(#scoreGrad)"
                dot={{ r: 4, fill: '#6366f1', strokeWidth: 0 }}
                activeDot={{ r: 6, fill: '#818cf8' }}
                animationDuration={1400}
                animationEasing="ease-out"
              />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Real-time updates feed */}
        <motion.div className="glass-panel p-5" variants={cardVar}>
          <div className="flex items-center justify-between mb-4">
            <div>
              <p className="text-xs uppercase tracking-widest text-white/40 mb-0.5">Live Feed</p>
              <h3 className="text-base font-bold text-white">Regulatory Updates</h3>
            </div>
            <span className="flex items-center gap-1.5 text-xs text-cyan-400 font-semibold">
              <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
              LIVE
            </span>
          </div>
          <div className="space-y-0.5">
            {updates.map((u, i) => (
              <motion.div
                key={i}
                className="feed-item px-2"
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1, duration: 0.4 }}
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-0.5">
                    <span className="text-[0.65rem] font-bold text-white/30 tabular-nums">{u.time}</span>
                    <span className="text-[0.62rem] px-1.5 py-0.5 rounded font-semibold"
                      style={{
                        background: 'rgba(255,255,255,0.06)',
                        color: 'rgba(255,255,255,0.45)'
                      }}>
                      {u.regulator}
                    </span>
                  </div>
                  <p className="text-xs font-medium text-white/75 truncate">{u.title}</p>
                </div>
                <span className={`risk-badge risk-badge-${u.risk.toLowerCase()} flex-shrink-0`}>
                  {u.risk}
                </span>
              </motion.div>
            ))}
          </div>
        </motion.div>
      </div>

      {/* Skeleton loaders row — loading state demo */}
      <motion.div className="glass-panel p-5" variants={cardVar}>
        <p className="text-xs uppercase tracking-widest text-white/30 mb-3">AI Processing</p>
        <div className="space-y-2">
          <div className="skeleton h-3 w-3/4" />
          <div className="skeleton h-3 w-1/2" />
          <div className="skeleton h-3 w-2/3" />
        </div>
        <p className="text-xs text-indigo-300 mt-3 animate-pulse">
          ✦ Analyzing new SEBI circular… extracting clause deltas…
        </p>
      </motion.div>
    </motion.div>
  );
}
