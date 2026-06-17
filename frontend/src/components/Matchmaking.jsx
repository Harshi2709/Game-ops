import { useState, useEffect } from 'react'

const API_BASE = '/api'

function Matchmaking() {
  const [matchmakingData, setMatchmakingData] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetchMatchmaking()
    const interval = setInterval(fetchMatchmaking, 15000) // Refresh every 15s
    return () => clearInterval(interval)
  }, [])

  const fetchMatchmaking = async () => {
    setLoading(true)
    try {
      const response = await fetch(`${API_BASE}/matchmaking/groups`)
      const data = await response.json()
      setMatchmakingData(data)
    } catch (error) {
      console.error('Failed to fetch matchmaking:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <div className="table-container" style={{ marginBottom: '30px' }}>
        <div className="table-header">
          <h2>🎮 Matchmaking Groups</h2>
          {matchmakingData && (
            <div className="table-meta">
              {matchmakingData.total_groups} groups • 
              {matchmakingData.total_players_matched} players matched • 
              {matchmakingData.cross_region_groups} cross-region
            </div>
          )}
        </div>
      </div>

      {loading ? (
        <div className="loading">Generating matchmaking groups...</div>
      ) : matchmakingData && matchmakingData.groups.length > 0 ? (
        <div className="matchmaking-grid">
          {matchmakingData.groups.map((group, idx) => (
            <div 
              key={idx} 
              className={`match-card ${group.cross_region ? 'cross-region' : ''}`}
            >
              <h3>
                {group.cross_region ? '🌍 ' : ''}
                {group.region} - {group.skill_tier}
              </h3>
              
              <div className="match-card-stats">
                <div>
                  <strong>Players:</strong>
                  <span>{group.player_count}</span>
                </div>
                <div>
                  <strong>Avg Ping:</strong>
                  <span>{group.avg_ping}ms</span>
                </div>
                <div>
                  <strong>Ping Range:</strong>
                  <span>{group.ping_range}ms</span>
                </div>
              </div>

              <div style={{ marginTop: '12px', fontSize: '13px', color: '#b0b0b0' }}>
                <strong>Players:</strong>
                {group.players.slice(0, 5).map((player, pidx) => (
                  <div key={pidx} style={{ marginLeft: '8px', marginTop: '4px' }}>
                    • {player.player_id} ({player.device}, {player.ping}ms)
                  </div>
                ))}
                {group.players.length > 5 && (
                  <div style={{ marginLeft: '8px', marginTop: '4px' }}>
                    + {group.players.length - 5} more
                  </div>
                )}
              </div>

              {group.connection_warning && (
                <div className="warning-banner">
                  ⚠️ {group.connection_warning}
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <h3>No matchmaking groups available</h3>
          <p>Need more players to form groups</p>
        </div>
      )}
    </div>
  )
}

export default Matchmaking
