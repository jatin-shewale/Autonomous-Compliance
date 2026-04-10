import { motion } from 'framer-motion';
import {
  LayoutDashboard, GitCompare, Zap, FileText, ClipboardList,
  Settings, MessageSquare, ShieldCheck, ChevronRight
} from 'lucide-react';
import { PageKey, useUIStore } from '../stores/useUIStore';

interface NavLink {
  key: PageKey;
  label: string;
  icon: React.ElementType;
  badge?: string;
}

const mainNav: NavLink[] = [
  { key: 'dashboard',  label: 'Dashboard',         icon: LayoutDashboard, badge: '3' },
  { key: 'change',     label: 'Change Intelligence',icon: GitCompare },
  { key: 'impact',     label: 'Impact Analysis',   icon: Zap },
  { key: 'reports',    label: 'Reports',            icon: FileText },
  { key: 'audit',      label: 'Audit Trail',        icon: ClipboardList },
];

const secondaryNav: NavLink[] = [
  { key: 'chatbot',  label: 'AI Co-Pilot',  icon: MessageSquare },
  { key: 'settings', label: 'Settings',     icon: Settings },
];

const sidebarVariants = {
  hidden: { x: -240, opacity: 0 },
  visible: { x: 0, opacity: 1, transition: { duration: 0.4, ease: 'easeInOut' } },
};

export default function Sidebar() {
  const { activePage, setActivePage } = useUIStore();

  return (
    <motion.aside
      className="sidebar"
      variants={sidebarVariants}
      initial="hidden"
      animate="visible"
    >
      {/* Logo */}
      <div className="sidebar-logo">
        <div className="flex items-center gap-2 mb-1">
          <div className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{ background: 'linear-gradient(135deg, #6366f1, #06b6d4)' }}>
            <ShieldCheck size={16} className="text-white" />
          </div>
          <div>
            <div className="sidebar-logo-text">RegIntel AI</div>
          </div>
        </div>
        <div className="sidebar-logo-sub ml-10">Compliance Co-Pilot</div>
      </div>

      {/* Main nav */}
      <div className="sidebar-section-label">Platform</div>
      {mainNav.map((item, i) => {
        const Icon = item.icon;
        const isActive = activePage === item.key;
        return (
          <motion.button
            key={item.key}
            className={`nav-item w-full ${isActive ? 'active' : ''}`}
            onClick={() => setActivePage(item.key)}
            initial={{ opacity: 0, x: -16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.06, duration: 0.35, ease: 'easeOut' }}
            whileHover={{ x: 2 }}
            whileTap={{ scale: 0.97 }}
            style={{ textAlign: 'left' }}
          >
            <Icon size={17} className="nav-icon" />
            <span className="flex-1">{item.label}</span>
            {item.badge && !isActive && (
              <span className="text-[0.6rem] font-bold px-1.5 py-0.5 rounded-full"
                style={{ background: 'rgba(244,63,94,0.2)', color: '#fda4af' }}>
                {item.badge}
              </span>
            )}
            {isActive && <ChevronRight size={13} className="opacity-40" />}
          </motion.button>
        );
      })}

      {/* Secondary nav */}
      <div className="sidebar-section-label mt-auto">Tools</div>
      {secondaryNav.map((item, i) => {
        const Icon = item.icon;
        const isActive = activePage === item.key;
        return (
          <motion.button
            key={item.key}
            className={`nav-item w-full ${isActive ? 'active' : ''}`}
            onClick={() => setActivePage(item.key)}
            initial={{ opacity: 0, x: -16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: (mainNav.length + i) * 0.06, duration: 0.35 }}
            whileHover={{ x: 2 }}
            whileTap={{ scale: 0.97 }}
            style={{ textAlign: 'left' }}
          >
            <Icon size={17} className="nav-icon" />
            <span className="flex-1">{item.label}</span>
            {isActive && <ChevronRight size={13} className="opacity-40" />}
          </motion.button>
        );
      })}

      {/* User footer */}
      <motion.div
        className="glass-panel-light mt-4 p-3"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.6 }}
      >
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white"
            style={{ background: 'linear-gradient(135deg, #6366f1, #a855f7)' }}>
            CF
          </div>
          <div className="min-w-0">
            <div className="text-xs font-semibold text-white/80 truncate">Chief Compliance</div>
            <div className="text-[0.62rem] text-white/40 truncate">Enterprise Plan</div>
          </div>
        </div>
      </motion.div>
    </motion.aside>
  );
}
