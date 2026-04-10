import { AnimatePresence, motion } from 'framer-motion';
import { useState } from 'react';
import { useUIStore } from './stores/useUIStore';
import './styles/index.css';

// Layout
import Sidebar from './components/Sidebar';
import Topbar from './components/Topbar';

// Pages
import LandingPage from './components/LandingPage';
import Dashboard from './components/Dashboard';
import ChangeIntelligence from './components/ChangeIntelligence';
import ImpactAnalysis from './components/ImpactAnalysis';
import Reports from './components/Reports';
import AuditTrail from './components/AuditTrail';
import SettingsPage from './components/SettingsPage';
import ChatbotPage from './components/ChatbotPage';

// Floating
import FloatingChatWidget from './components/FloatingChatWidget';
import ChatModal from './components/ChatModal';
import { Toast } from './components/Toast';

const pageVariants = {
  hidden:  { opacity: 0, y: 18 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.42, ease: 'easeOut' } },
  exit:    { opacity: 0, y: -10, transition: { duration: 0.25, ease: 'easeIn' } },
};

// Floating particles for landing bg
function Particles() {
  return (
    <div className="particles-container">
      {Array.from({ length: 10 }).map((_, i) => (
        <div key={i} className="particle" />
      ))}
    </div>
  );
}

function PageContent() {
  const { activePage } = useUIStore();

  const pageMap: Record<string, React.ReactNode> = {
    landing:   <LandingPage />,
    dashboard: <Dashboard />,
    change:    <ChangeIntelligence />,
    impact:    <ImpactAnalysis />,
    reports:   <Reports />,
    audit:     <AuditTrail />,
    settings:  <SettingsPage />,
    chatbot:   <ChatbotPage />,
  };

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={activePage}
        variants={pageVariants}
        initial="hidden"
        animate="visible"
        exit="exit"
      >
        {pageMap[activePage]}
      </motion.div>
    </AnimatePresence>
  );
}

export default function App() {
  const { activePage } = useUIStore();
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const isLanding = activePage === 'landing';

  return (
    <>
      {/* Background */}
      <div className="app-bg" />
      <Particles />

      {/* Toast notification */}
      <Toast
        message="New RBI update detected — Clause-level diff ready for review"
        type="high"
        duration={7000}
      />

      {isLanding ? (
        // Landing page — full screen, no chrome
        <LandingPage />
      ) : (
        // Dashboard layout
        <div className="app-layout">
          {/* Sidebar */}
          <AnimatePresence>
            {sidebarOpen && (
              <motion.div
                style={{ gridRow: '1 / -1' }}
                initial={{ x: -240, opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                exit={{ x: -240, opacity: 0 }}
                transition={{ duration: 0.35, ease: 'easeInOut' }}
              >
                <Sidebar />
              </motion.div>
            )}
          </AnimatePresence>

          {/* Topbar */}
          <Topbar
            onToggleSidebar={() => setSidebarOpen((v) => !v)}
            sidebarOpen={sidebarOpen}
          />

          {/* Main content */}
          <main className="page-main" style={{ gridColumn: sidebarOpen ? 2 : '1 / -1' }}>
            <PageContent />
          </main>
        </div>
      )}

      {/* Floating chat widget (always visible except landing) */}
      {!isLanding && (
        <>
          <FloatingChatWidget isOpen={isChatOpen} onToggle={() => setIsChatOpen((v) => !v)} />
          <ChatModal isOpen={isChatOpen} onClose={() => setIsChatOpen(false)} />
        </>
      )}
    </>
  );
}
