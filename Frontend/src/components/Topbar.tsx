import { motion, AnimatePresence } from 'framer-motion';
import { Bell, Search, Menu, X } from 'lucide-react';
import { useUIStore, PageKey } from '../stores/useUIStore';

const pageTitles: Record<PageKey, string> = {
  landing: 'Welcome',
  dashboard: 'Dashboard',
  change: 'Change Intelligence',
  impact: 'Impact Analysis',
  reports: 'Reports',
  audit: 'Audit Trail',
  settings: 'Settings',
  chatbot: 'AI Co-Pilot',
};

interface TopbarProps {
  onToggleSidebar: () => void;
  sidebarOpen: boolean;
}

export default function Topbar({ onToggleSidebar, sidebarOpen }: TopbarProps) {
  const { activePage, notifications, clearNotifications } = useUIStore();

  return (
    <motion.header
      className="topbar"
      initial={{ opacity: 0, y: -12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: 'easeOut' }}
    >
      <div className="flex items-center gap-3">
        <button
          className="notif-btn md:hidden"
          onClick={onToggleSidebar}
          aria-label="Toggle menu"
        >
          {sidebarOpen ? <X size={16} /> : <Menu size={16} />}
        </button>
        <div>
          <h1 className="topbar-title">{pageTitles[activePage]}</h1>
          <p className="text-[0.65rem] text-white/35 font-medium tracking-wide">
            RegIntel AI • Compliance Intelligence Platform
          </p>
        </div>
      </div>

      <div className="topbar-right">
        {/* Live status */}
        <div className="status-badge hidden sm:flex">
          <span className="status-dot" />
          Live
        </div>

        {/* Search */}
        <button className="notif-btn hidden md:flex" aria-label="Search">
          <Search size={15} />
        </button>

        {/* Notifications */}
        <button
          className="notif-btn"
          onClick={clearNotifications}
          aria-label="Notifications"
        >
          <Bell size={15} />
          <AnimatePresence>
            {notifications > 0 && (
              <motion.span
                className="notif-dot"
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                exit={{ scale: 0 }}
              />
            )}
          </AnimatePresence>
        </button>

        {/* Avatar */}
        <motion.div
          className="w-8 h-8 rounded-full text-xs font-bold text-white flex items-center justify-center cursor-pointer"
          style={{ background: 'linear-gradient(135deg, #6366f1, #a855f7)' }}
          whileHover={{ scale: 1.08 }}
          whileTap={{ scale: 0.95 }}
        >
          CF
        </motion.div>
      </div>
    </motion.header>
  );
}
