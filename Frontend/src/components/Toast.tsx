import { AnimatePresence, motion } from 'framer-motion';
import { AlertTriangle, X } from 'lucide-react';
import { useEffect, useState } from 'react';

interface ToastProps {
  message: string;
  duration?: number;
  type?: 'high' | 'medium' | 'info';
}

export function Toast({ message, duration = 6000, type = 'high' }: ToastProps) {
  const [visible, setVisible] = useState(true);

  useEffect(() => {
    const t = setTimeout(() => setVisible(false), duration);
    return () => clearTimeout(t);
  }, [duration]);

  const colors = {
    high:   { border: 'rgba(244,63,94,0.4)',  bg: 'rgba(244,63,94,0.1)',  icon: '#f43f5e', dot: '#f43f5e' },
    medium: { border: 'rgba(245,158,11,0.4)', bg: 'rgba(245,158,11,0.1)', icon: '#f59e0b', dot: '#f59e0b' },
    info:   { border: 'rgba(99,102,241,0.4)', bg: 'rgba(99,102,241,0.1)', icon: '#818cf8', dot: '#818cf8' },
  }[type];

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          className="toast"
          style={{
            border: `1px solid ${colors.border}`,
            background: `rgba(3,7,18,0.92)`,
            boxShadow: `0 8px 40px ${colors.bg}, 0 4px 20px rgba(0,0,0,0.5)`,
          }}
          initial={{ opacity: 0, x: 80, scale: 0.9 }}
          animate={{ opacity: 1, x: 0, scale: 1, transition: { type: 'spring', stiffness: 400, damping: 24 } }}
          exit={{ opacity: 0, x: 80, scale: 0.95, transition: { duration: 0.25 } }}
        >
          <div className="w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0"
            style={{ background: colors.bg }}>
            <AlertTriangle size={15} style={{ color: colors.icon }} />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-1.5 mb-0.5">
              <span className="w-1.5 h-1.5 rounded-full animate-pulse" style={{ background: colors.dot }} />
              <span className="text-[0.6rem] font-bold uppercase tracking-widest"
                style={{ color: colors.icon }}>
                {type === 'high' ? 'High Risk' : type === 'medium' ? 'Medium Risk' : 'Update'}
              </span>
            </div>
            <p className="text-xs font-medium text-white/80 truncate">{message}</p>
          </div>
          <button onClick={() => setVisible(false)}
            className="text-white/30 hover:text-white/60 transition flex-shrink-0">
            <X size={14} />
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
