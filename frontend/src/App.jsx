import { useState, useEffect } from 'react'
import Leaderboard from './components/Leaderboard'
import FlaggedPlayers from './components/FlaggedPlayers'
import Matchmaking from './components/Matchmaking'
import Upload from './components/Upload'

const API_BASE = '/api'

function App() {
  const [activeTab, setActiveTab] = useState('leaderboard')
  const [eventStats, setEventStats] = useState(null)

  useEffect(() => {
    fetchEventStats()
    const interval = setInterval(fetchEventStats, 10000) // Refresh every 10s
    return () => clearInterval(interval)
  }, [])

  const fetchEventStats = async () => {
    try {
      const response = await fetch(`${API_BASE}/stats/event`)
      const data = await response.json()
      setEventStats(data)
    } catch (error) {
      console.error('Failed to fetch event stats:', error)
    }
  }

  const renderContent = () => {
    switch (activeTab) {
      case 'leaderboard':
        return <Leaderboard />
      case 'flagged':
        return <FlaggedPlayers onReview={fetchEventStats} />
      case 'matchmaking':
        return <Matchmaking />
      case 'upload':
        return <Upload onUpload={fetchEventStats} />
      default:
        return <Leaderboard />
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Game Ops Dashboard</h1>
        <div className="event-banner">
          {eventStats && (
            <>
              <div className="stat-chip">
                <span>Total Matches:</span>
                <strong>{eventStats.total_matches}</strong>
              </div>
              <div className="stat-chip">
                <span>Players:</span>
                <strong>{eventStats.total_players}</strong>
              </div>
              <div className="stat-chip">
                <span>Flagged:</span>
                <strong>{eventStats.validation_breakdown.flagged}</strong>
              </div>
              <div className="stat-chip">
                <span>Auto-Rejected:</span>
                <strong>{eventStats.validation_breakdown.auto_rejected}</strong>
              </div>
              <div className="stat-chip">
                <span>Elapsed:</span>
                <strong>{eventStats.elapsed_minutes} min</strong>
              </div>
              <div className={`phase-indicator ${eventStats.ml_phase_active ? '' : 'rule-based'}`}>
                {eventStats.ml_phase_active ? '🤖 ML Phase Active' : '📋 Rule-Based Phase'}
              </div>
            </>
          )}
        </div>
      </header>

      <nav className="nav-tabs">
        <button
          className={`nav-tab ${activeTab === 'leaderboard' ? 'active' : ''}`}
          onClick={() => setActiveTab('leaderboard')}
        >
          🏆 Leaderboard
        </button>
        <button
          className={`nav-tab ${activeTab === 'flagged' ? 'active' : ''}`}
          onClick={() => setActiveTab('flagged')}
        >
          🚩 Flagged Players
        </button>
        <button
          className={`nav-tab ${activeTab === 'matchmaking' ? 'active' : ''}`}
          onClick={() => setActiveTab('matchmaking')}
        >
          🎮 Matchmaking
        </button>
        <button
          className={`nav-tab ${activeTab === 'upload' ? 'active' : ''}`}
          onClick={() => setActiveTab('upload')}
        >
          📤 Upload Data
        </button>
      </nav>

      <div className="content">
        {renderContent()}
      </div>
    </div>
  )
}

export default App
