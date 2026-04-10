import { motion } from 'framer-motion';
import { useState } from 'react';
import { Bell, Globe, Sliders, Mail, Shield, Plus, Save } from 'lucide-react';

const regulators = ['RBI', 'SEBI', 'MCA', 'IRDAI', 'PFRDA', 'FEMA'];

interface ToggleProps {
  value: boolean;
  onToggle: () => void;
}

function Toggle({ value, onToggle }: ToggleProps) {
  return (
    <motion.div
      className={`toggle-wrap ${value ? 'on' : 'off'}`}
      onClick={onToggle}
      whileTap={{ scale: 0.95 }}
      role="switch"
      aria-checked={value}
    >
      <motion.div
        className="toggle-thumb"
        layout
        transition={{ type: 'spring', stiffness: 700, damping: 30 }}
      />
    </motion.div>
  );
}

const pageVar = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.09 } },
};

const itemVar = {
  hidden: { opacity: 0, y: 14 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: 'easeOut' } },
};

export default function SettingsPage() {
  const [emailAlerts, setEmailAlerts] = useState(true);
  const [weeklyDigest, setWeeklyDigest] = useState(true);
  const [flashAlerts, setFlashAlerts] = useState(true);
  const [slackAlerts, setSlackAlerts] = useState(false);
  const [selectedRegs, setSelectedRegs] = useState<string[]>(['RBI', 'SEBI', 'MCA']);
  const [highThreshold, setHighThreshold] = useState(90);
  const [medThreshold, setMedThreshold] = useState(70);
  const [email, setEmail] = useState('compliance@enterprise.com');
  const [saved, setSaved] = useState(false);

  const toggleReg = (reg: string) => {
    setSelectedRegs((prev) =>
      prev.includes(reg) ? prev.filter((r) => r !== reg) : [...prev, reg]
    );
  };

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  return (
    <motion.div className="space-y-6" variants={pageVar} initial="hidden" animate="visible">
      <motion.div variants={itemVar} className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="page-heading">Platform <span className="gradient-text">Settings</span></h2>
          <p className="page-sub">Configure alerts, regulators, risk thresholds, and integrations</p>
        </div>
        <motion.button
          className={`btn-primary text-sm ${saved ? 'opacity-80' : ''}`}
          onClick={handleSave}
          whileHover={{ scale: 1.04 }}
          whileTap={{ scale: 0.96 }}
        >
          <Save size={14} />
          {saved ? '✓ Saved' : 'Save Changes'}
        </motion.button>
      </motion.div>

      {/* Email Alerts */}
      <motion.div className="glass-panel p-6 space-y-5" variants={itemVar}>
        <div className="flex items-center gap-3 mb-2">
          <div className="w-9 h-9 rounded-xl flex items-center justify-center"
            style={{ background: 'rgba(99,102,241,0.12)', border: '1px solid rgba(99,102,241,0.2)' }}>
            <Bell size={17} className="text-indigo-400" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Notification Alerts</h3>
            <p className="text-xs text-white/40">Configure how and when you receive compliance alerts</p>
          </div>
        </div>

        <div className="space-y-4">
          {[
            { label: 'Email Alerts', desc: 'Receive compliance updates via email', value: emailAlerts, onToggle: () => setEmailAlerts((v) => !v) },
            { label: 'Weekly Digest', desc: 'Sunday summary of all regulatory changes', value: weeklyDigest, onToggle: () => setWeeklyDigest((v) => !v) },
            { label: 'Flash Alerts', desc: 'Instant notifications for high-risk changes', value: flashAlerts, onToggle: () => setFlashAlerts((v) => !v) },
            { label: 'Slack Integration', desc: 'Push alerts to Slack compliance channel', value: slackAlerts, onToggle: () => setSlackAlerts((v) => !v) },
          ].map(({ label, desc, value, onToggle }) => (
            <div key={label} className="flex items-center justify-between gap-4 py-1">
              <div>
                <div className="text-sm font-semibold text-white/80">{label}</div>
                <div className="text-xs text-white/40">{desc}</div>
              </div>
              <Toggle value={value} onToggle={onToggle} />
            </div>
          ))}
        </div>

        <div className="pt-2 border-t border-white/06">
          <label className="text-xs font-semibold text-white/50 block mb-2">
            <Mail size={11} className="inline mr-1" />
            Alert Email Address
          </label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-xl px-4 py-2.5 text-sm text-white/80 outline-none transition-all"
            style={{
              background: 'rgba(255,255,255,0.05)',
              border: '1px solid rgba(255,255,255,0.1)',
            }}
            onFocus={(e) => (e.target.style.borderColor = 'rgba(99,102,241,0.5)')}
            onBlur={(e) => (e.target.style.borderColor = 'rgba(255,255,255,0.1)')}
          />
        </div>
      </motion.div>

      {/* Regulators */}
      <motion.div className="glass-panel p-6 space-y-4" variants={itemVar}>
        <div className="flex items-center gap-3 mb-1">
          <div className="w-9 h-9 rounded-xl flex items-center justify-center"
            style={{ background: 'rgba(6,182,212,0.12)', border: '1px solid rgba(6,182,212,0.2)' }}>
            <Globe size={17} className="text-cyan-400" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Regulator Scope</h3>
            <p className="text-xs text-white/40">Select which regulators to monitor in real-time</p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2.5">
          {regulators.map((reg) => {
            const active = selectedRegs.includes(reg);
            return (
              <motion.button
                key={reg}
                onClick={() => toggleReg(reg)}
                className="px-4 py-2 rounded-xl text-sm font-semibold transition-all"
                style={{
                  background: active ? 'rgba(99,102,241,0.2)' : 'rgba(255,255,255,0.05)',
                  border: `1px solid ${active ? 'rgba(99,102,241,0.45)' : 'rgba(255,255,255,0.1)'}`,
                  color: active ? '#a5b4fc' : 'rgba(255,255,255,0.45)',
                }}
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                {active ? '✓ ' : '+ '}{reg}
              </motion.button>
            );
          })}
        </div>
        <button className="flex items-center gap-1.5 text-xs text-indigo-400 hover:text-indigo-300 transition">
          <Plus size={12} />
          Add custom regulator feed
        </button>
      </motion.div>

      {/* Risk Thresholds */}
      <motion.div className="glass-panel p-6 space-y-5" variants={itemVar}>
        <div className="flex items-center gap-3 mb-1">
          <div className="w-9 h-9 rounded-xl flex items-center justify-center"
            style={{ background: 'rgba(245,158,11,0.12)', border: '1px solid rgba(245,158,11,0.2)' }}>
            <Sliders size={17} className="text-amber-400" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Risk Thresholds</h3>
            <p className="text-xs text-white/40">Customize severity sensitivity for AI risk classification</p>
          </div>
        </div>

        {[
          { label: 'High Risk Threshold', color: '#f43f5e', value: highThreshold, setValue: setHighThreshold, desc: `≥ ${highThreshold}% severity score` },
          { label: 'Medium Risk Threshold', color: '#f59e0b', value: medThreshold, setValue: setMedThreshold, desc: `${medThreshold}–${highThreshold - 1}% severity score` },
        ].map(({ label, color, value, setValue, desc }) => (
          <div key={label} className="space-y-2">
            <div className="flex justify-between items-center">
              <div>
                <span className="text-sm font-semibold text-white/75">{label}</span>
                <div className="text-xs text-white/35">{desc}</div>
              </div>
              <span className="text-sm font-bold" style={{ color }}>{value}%</span>
            </div>
            <input
              type="range"
              min={50}
              max={99}
              value={value}
              onChange={(e) => setValue(Number(e.target.value))}
              className="w-full h-1.5 rounded-full cursor-pointer outline-none appearance-none"
              style={{ accentColor: color }}
            />
          </div>
        ))}

        <div className="glass-panel-light p-3 rounded-xl">
          <div className="flex items-center gap-2">
            <Shield size={13} className="text-indigo-400" />
            <p className="text-xs text-white/50">
              Low Risk: &lt; {medThreshold}% severity. All changes below this are logged but not alerted.
            </p>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
