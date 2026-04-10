import { motion, AnimatePresence } from 'framer-motion';
import { MessageSquare, X } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onToggle: () => void;
}

export default function FloatingChatWidget({ isOpen, onToggle }: Props) {
  return (
    <motion.button
      className="fixed bottom-6 right-6 z-40 w-14 h-14 rounded-full flex items-center justify-center shadow-2xl"
      style={{
        background: 'linear-gradient(135deg, #6366f1, #7c3aed)',
        boxShadow: '0 8px 40px rgba(99,102,241,0.45)',
      }}
      onClick={onToggle}
      whileHover={{ scale: 1.12 }}
      whileTap={{ scale: 0.92 }}
      animate={{
        boxShadow: isOpen
          ? '0 8px 40px rgba(99,102,241,0.6)'
          : ['0 8px 40px rgba(99,102,241,0.45)', '0 8px 60px rgba(99,102,241,0.65)', '0 8px 40px rgba(99,102,241,0.45)'],
      }}
      transition={isOpen ? { duration: 0.2 } : { repeat: Infinity, duration: 2.5, ease: 'easeInOut' }}
      aria-label="Toggle AI Chat"
    >
      <AnimatePresence mode="wait">
        {isOpen ? (
          <motion.span
            key="x"
            initial={{ rotate: -90, opacity: 0 }}
            animate={{ rotate: 0, opacity: 1 }}
            exit={{ rotate: 90, opacity: 0 }}
            transition={{ duration: 0.2 }}
          >
            <X size={22} className="text-white" />
          </motion.span>
        ) : (
          <motion.span
            key="msg"
            initial={{ rotate: 90, opacity: 0 }}
            animate={{ rotate: 0, opacity: 1 }}
            exit={{ rotate: -90, opacity: 0 }}
            transition={{ duration: 0.2 }}
          >
            <MessageSquare size={22} className="text-white" />
          </motion.span>
        )}
      </AnimatePresence>

      {/* Pulse ring */}
      {!isOpen && (
        <motion.div
          className="absolute inset-0 rounded-full border-2 border-indigo-400"
          animate={{ scale: [1, 1.5, 1.5], opacity: [0.7, 0, 0] }}
          transition={{ repeat: Infinity, duration: 2.2, ease: 'easeOut' }}
        />
      )}
    </motion.button>
  );
}
