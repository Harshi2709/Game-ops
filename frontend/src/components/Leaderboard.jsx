import { useState, useEffect } from 'react'

const API_BASE = '/api'

const REGIONS = ['Global', 'India', 'SEA', 'Europe', 'NA', 'LATAM', 'ME']

function Leaderboard() {
  const [selectedRegion, setSelectedRegion] = useState('Global')
  const [leaderboard, setLeaderboard] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetchLeaderboard()
    const interval = setInterval(fetchLeaderboard, 60000) // Refresh every 60s
    return () => clearInterval(interval)
  }, [selectedRegion])

  const fetchLeaderboard = async () => {
    setLoading(true)
    try {
      const endpoint = selectedRegion === 'Global'
        ? `${API_BASE}/leaderboard/global`
        : `${API_BASE}/leaderboard/region/${selectedRegion}`
      
      const response = await fetch(endpoint)
      const data = await response.json()
      setLeaderboard(data)
    } catch (error) {
      console.error('Failed to fetch leaderboard:', error)
    } finally {
      setLoading(false)
    }
  }

  const formatDate = (isoString) => {
    if (!isoString) return '-'
    const date = new Date(isoString)
    return date.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div>
      <div className="region-selector">
        {REGIONS.map(region => (
          <button
            key={region}
            className={`region-btn ${selectedRegion === region ? 'active' : ''}`}
            onClick={() => setSelectedRegion(region)}
          >
            {region}
          </button>
        ))}
      </div>

      <div className="table-container">
        <div className="table-header">
          <h2>
            {selectedRegion === 'Global' ? 'Global Leaderboard' : `${selectedRegion} Leaderboard`}
          </h2>
          {leaderboard && (
            <div className="table-meta">
              {leaderboard.total_players} players • Updated: {formatDate(leaderboard.last_updated)}
            </div>
          )}
        </div>

        {loading ? (
          <div className="loading">Loading leaderboard...</div>
        ) : leaderboard && leaderboard.leaderboard.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>Rank</th>
                <th>Player ID</th>
                <th>Score</th>
                <th>Kills</th>
                <th>Deaths</th>
                <th>K/D</th>
                <th>Ping</th>
                <th>Region</th>
                <th>Tier</th>
                <th>Submitted</th>
              </tr>
            </thead>
            <tbody>
              {leaderboard.leaderboard.map((player) => (
                <tr key={player.player_id}>
                  <td>
                    <div className={`rank-badge ${player.rank <= 3 ? 'top-3' : player.rank <= 10 ? 'top-10' : ''}`}>
                      {player.rank}
                    </div>
                  </td>
                  <td><strong>{player.player_id}</strong></td>
                  <td><strong style={{ color: '#4fc3f7' }}>{player.score.toLocaleString()}</strong></td>
                  <td>{player.kills}</td>
                  <td>{player.deaths}</td>
                  <td>{(player.kills / Math.max(player.deaths, 1)).toFixed(2)}</td>
                  <td>{player.ping}ms</td>
                  <td>{player.region}</td>
                  <td>
                    <span className={`tier-badge ${player.skill_tier.toLowerCase()}`}>
                      {player.skill_tier}
                    </span>
                  </td>
                  <td>{formatDate(player.submitted_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="empty-state">
            <h3>No players on leaderboard yet</h3>
            <p>Submit some matches to see rankings</p>
          </div>
        )}
      </div>
    </div>
  )
}

export default Leaderboard
