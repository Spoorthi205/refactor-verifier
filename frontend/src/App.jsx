import { useState } from 'react';
import { USE_MOCK } from './api/index.js';
import { OfflineBanner } from './components/States.jsx';
import { useBackendStatus } from './hooks/useBackendStatus.js';
import DashboardScreen from './screens/DashboardScreen.jsx';
import HistoryScreen from './screens/HistoryScreen.jsx';
import RefactorScreen from './screens/RefactorScreen.jsx';

const TABS = ['Refactor', 'History', 'Dashboard'];

export default function App() {
  const [tab, setTab] = useState('Refactor');
  const online = useBackendStatus();

  return (
    <div className="app">
      <header>
        <div className="header-title">
          <h1>Refactor Verifier</h1>
          {USE_MOCK && <span className="badge badge-mock">Mock data</span>}
        </div>
        <nav>
          {TABS.map((name) => (
            <button key={name} className={name === tab ? 'tab tab-active' : 'tab'} onClick={() => setTab(name)}>
              {name}
            </button>
          ))}
        </nav>
      </header>
      {!online && <OfflineBanner />}
      <main>
        {/* Refactor stays mounted (just hidden) so the editors keep their text when you switch tabs.
            History and Dashboard are mounted fresh each visit so they always show current data. */}
        <div hidden={tab !== 'Refactor'}><RefactorScreen /></div>
        {tab === 'History' && <HistoryScreen />}
        {tab === 'Dashboard' && <DashboardScreen />}
      </main>
    </div>
  );
}
