import { useState } from 'react'

const API_BASE = '/api'

function Upload({ onUpload }) {
  const [uploadType, setUploadType] = useState('csv')
  const [file, setFile] = useState(null)
  const [formData, setFormData] = useState({
    player_id: '',
    match_id: '',
    region: 'India',
    device: 'PC',
    ping: '',
    score: '',
    kills: '',
    deaths: '',
    match_duration_seconds: '',
    disconnect_flag: false
  })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleFileChange = (e) => {
    setFile(e.target.files[0])
  }

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target
    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value
    })
  }

  const handleCsvUpload = async (e) => {
    e.preventDefault()
    
    if (!file) {
      alert('Please select a CSV file')
      return
    }

    setLoading(true)
    setResult(null)

    const formDataObj = new FormData()
    formDataObj.append('file', file)

    try {
      const response = await fetch(`${API_BASE}/submit-batch`, {
        method: 'POST',
        body: formDataObj
      })

      const data = await response.json()
      
      if (response.ok) {
        setResult({
          type: 'success',
          message: `Successfully processed ${data.total_processed} matches`,
          details: data.results
        })
        setFile(null)
        if (onUpload) onUpload()
      } else {
        setResult({
          type: 'error',
          message: 'Failed to upload CSV',
          details: data
        })
      }
    } catch (error) {
      setResult({
        type: 'error',
        message: 'Error uploading file: ' + error.message
      })
    } finally {
      setLoading(false)
    }
  }

  const handleSingleSubmit = async (e) => {
    e.preventDefault()
    
    setLoading(true)
    setResult(null)

    try {
      const payload = {
        ...formData,
        ping: parseInt(formData.ping),
        score: parseInt(formData.score),
        kills: parseInt(formData.kills),
        deaths: parseInt(formData.deaths),
        match_duration_seconds: parseInt(formData.match_duration_seconds)
      }

      const response = await fetch(`${API_BASE}/submit-score`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })

      const data = await response.json()
      
      if (response.ok) {
        setResult({
          type: 'success',
          message: `Match submitted: ${data.validation_tier}`,
          details: data
        })
        // Reset form
        setFormData({
          player_id: '',
          match_id: '',
          region: 'India',
          device: 'PC',
          ping: '',
          score: '',
          kills: '',
          deaths: '',
          match_duration_seconds: '',
          disconnect_flag: false
        })
        if (onUpload) onUpload()
      } else {
        setResult({
          type: 'error',
          message: data.detail || 'Failed to submit match'
        })
      }
    } catch (error) {
      setResult({
        type: 'error',
        message: 'Error submitting match: ' + error.message
      })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="upload-section">
      <div style={{ marginBottom: '30px' }}>
        <div style={{ display: 'flex', gap: '10px', marginBottom: '20px' }}>
          <button
            className={`region-btn ${uploadType === 'csv' ? 'active' : ''}`}
            onClick={() => setUploadType('csv')}
          >
            CSV Upload
          </button>
          <button
            className={`region-btn ${uploadType === 'form' ? 'active' : ''}`}
            onClick={() => setUploadType('form')}
          >
            Single Match
          </button>
        </div>
      </div>

      {uploadType === 'csv' ? (
        <form onSubmit={handleCsvUpload}>
          <h2>Upload Match Data (CSV)</h2>
          <p style={{ color: '#9e9e9e', marginBottom: '20px', fontSize: '14px' }}>
            Upload a CSV file with columns: player_id, match_id, region, device, ping, score, kills, deaths, match_duration_seconds
          </p>
          
          <div className="form-group">
            <label>CSV File</label>
            <input
              type="file"
              accept=".csv"
              onChange={handleFileChange}
              required
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading}
          >
            {loading ? 'Uploading...' : 'Upload CSV'}
          </button>
        </form>
      ) : (
        <form onSubmit={handleSingleSubmit}>
          <h2>Submit Single Match</h2>
          
          <div className="form-group">
            <label>Player ID</label>
            <input
              type="text"
              name="player_id"
              value={formData.player_id}
              onChange={handleInputChange}
              placeholder="P001"
              required
            />
          </div>

          <div className="form-group">
            <label>Match ID</label>
            <input
              type="text"
              name="match_id"
              value={formData.match_id}
              onChange={handleInputChange}
              placeholder="M001"
              required
            />
          </div>

          <div className="form-group">
            <label>Region</label>
            <select name="region" value={formData.region} onChange={handleInputChange}>
              <option value="India">India</option>
              <option value="SEA">SEA</option>
              <option value="Europe">Europe</option>
              <option value="NA">NA</option>
              <option value="LATAM">LATAM</option>
              <option value="ME">ME</option>
            </select>
          </div>

          <div className="form-group">
            <label>Device</label>
            <select name="device" value={formData.device} onChange={handleInputChange}>
              <option value="PC">PC</option>
              <option value="Android">Android</option>
              <option value="iOS">iOS</option>
              <option value="Console">Console</option>
            </select>
          </div>

          <div className="form-group">
            <label>Ping (ms)</label>
            <input
              type="number"
              name="ping"
              value={formData.ping}
              onChange={handleInputChange}
              placeholder="50"
              required
            />
          </div>

          <div className="form-group">
            <label>Score</label>
            <input
              type="number"
              name="score"
              value={formData.score}
              onChange={handleInputChange}
              placeholder="3000"
              required
            />
          </div>

          <div className="form-group">
            <label>Kills</label>
            <input
              type="number"
              name="kills"
              value={formData.kills}
              onChange={handleInputChange}
              placeholder="20"
              required
            />
          </div>

          <div className="form-group">
            <label>Deaths</label>
            <input
              type="number"
              name="deaths"
              value={formData.deaths}
              onChange={handleInputChange}
              placeholder="5"
              required
            />
          </div>

          <div className="form-group">
            <label>Match Duration (seconds)</label>
            <input
              type="number"
              name="match_duration_seconds"
              value={formData.match_duration_seconds}
              onChange={handleInputChange}
              placeholder="420"
              required
            />
          </div>

          <div className="form-group" style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <input
              type="checkbox"
              name="disconnect_flag"
              checked={formData.disconnect_flag}
              onChange={handleInputChange}
              style={{ width: 'auto' }}
            />
            <label style={{ marginBottom: 0 }}>Disconnect Flag</label>
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading}
          >
            {loading ? 'Submitting...' : 'Submit Match'}
          </button>
        </form>
      )}

      {result && (
        <div className={`result-message ${result.type}`}>
          <strong>{result.message}</strong>
          {result.details && result.details.rules_triggered && (
            <div style={{ marginTop: '8px', fontSize: '13px' }}>
              Rules: {result.details.rules_triggered.join(', ')}
            </div>
          )}
          {result.details && result.details.anomaly_score !== null && (
            <div style={{ marginTop: '4px', fontSize: '13px' }}>
              Anomaly Score: {result.details.anomaly_score.toFixed(3)}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default Upload
