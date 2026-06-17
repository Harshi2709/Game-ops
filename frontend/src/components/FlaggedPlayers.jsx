import { useState, useEffect } from 'react'

const API_BASE = '/api'

function FlaggedPlayers({ onReview }) {
  const [flaggedData, setFlaggedData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [reviewing, setReviewing] = useState({})

  useEffect(() => {
    fetchFlaggedPlayers()
    const interval = setInterval(fetchFlaggedPlayers, 30000) // Refresh every 30s
    return () => clearInterval(interval)
  }, [])

  const fetchFlaggedPlayers = async () => {
    setLoading(true)
    try {
      const response = await fetch(`${API_BASE}/flagged-players`)
      const data = await response.json()
      setFlaggedData(data)
    } catch (error) {
      console.error('Failed to fetch flagged players:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleReview = async (matchId, decision) => {
    setReviewing({ ...reviewing, [matchId]: true })
    
    try {
      const response = await fetch(`${API_BASE}/flagged-players/${matchId}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision, reviewer: 'admin' })
      })

      if (response.ok) {
        fetchFlaggedPlayers()
        if (onReview) onReview()
      } else {
        alert('Failed to review match')
      }
    } catch (error) {
      console.error('Failed to review match:', error)
      alert('Error reviewing match')
    } finally {
      setReviewing({ ...reviewing, [matchId]: false })
    }
  }

  const formatDate = (isoString) => {
    const date = new Date(isoString)
    return date.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="table-container">
      <div className="table-header">
        <h2>🚩 Flagged Players - Review Queue</h2>
        {flaggedData && (
          <div className="table-meta">
            {flaggedData.total_flagged} flagged • 
            {flaggedData.ml_phase_active ? ' ML Phase (ordered by anomaly score)' : ' Rule-Based Phase (FIFO)'}
          </div>
        )}
      </div>

      {loading ? (
        <div className="loading">Loading flagged players...</div>
      ) : flaggedData && flaggedData.flagged_players.length > 0 ? (
        <table>
          <thead>
            <tr>
              <th>Match ID</th>
              <th>Player ID</th>
              <th>Status</th>
              <th>Rules Triggered</th>
              <th>Anomaly Score</th>
              <th>Match Stats</th>
              <th>Flagged At</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {flaggedData.flagged_players.map((item) => (
              <tr key={item.match_id}>
                <td><code>{item.match_id}</code></td>
                <td><strong>{item.player_id}</strong></td>
                <td>
                  <span className={`status-badge ${item.validation_tier}`}>
                    {item.validation_tier.replace('_', ' ').toUpperCase()}
                  </span>
                </td>
                <td>
                  <div className="rules-list">
                    {item.rules_triggered.map((rule, idx) => (
                      <div key={idx}>• {rule}</div>
                    ))}
                  </div>
                </td>
                <td>
                  {item.anomaly_score !== null ? (
                    <span className="anomaly-score">{item.anomaly_score.toFixed(3)}</span>
                  ) : (
                    <span style={{ color: '#757575' }}>N/A</span>
                  )}
                </td>
                <td>
                  {item.match_details && (
                    <div style={{ fontSize: '13px' }}>
                      Score: {item.match_details.score} | 
                      K/D: {item.match_details.kills}/{item.match_details.deaths} | 
                      {item.match_details.duration}s | 
                      {item.match_details.ping}ms
                    </div>
                  )}
                </td>
                <td>{formatDate(item.flagged_at)}</td>
                <td>
                  <div className="btn-group">
                    <button
                      className="btn btn-success"
                      onClick={() => handleReview(item.match_id, 'cleared')}
                      disabled={reviewing[item.match_id]}
                    >
                      Clear
                    </button>
                    <button
                      className="btn btn-danger"
                      onClick={() => handleReview(item.match_id, 'confirmed_cheat')}
                      disabled={reviewing[item.match_id]}
                    >
                      Ban
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div className="empty-state">
          <h3>No flagged players</h3>
          <p>All submissions are clean ✅</p>
        </div>
      )}
    </div>
  )
}

export default FlaggedPlayers
