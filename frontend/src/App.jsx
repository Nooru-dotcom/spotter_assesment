import { useState } from 'react'
import axios from 'axios'
import Map from './components/Map'
import './index.css'

function App() {
  const [formData, setFormData] = useState({
    current_location: '',
    pickup_location: '',
    dropoff_location: '',
    current_cycle_used: ''
  })
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)
  const [error, setError] = useState('')

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResults(null)
    try {
      const res = await axios.post('http://localhost:8001/api/route-log/', formData)
      setResults(res.data)
    } catch (err) {
      setError(err.response?.data?.error || 'An error occurred')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-container">
      <header className="header">
        <h1 className="logo">Spotter<span>Log</span></h1>
        <p>Automated HOS Compliance & ELD Generation</p>
      </header>

      <main className="main-content">
        <div className="card form-card">
          <h2>Trip Details</h2>
          <form onSubmit={handleSubmit} className="trip-form">
            <div className="input-group">
              <label>Current Location</label>
              <input type="text" name="current_location" value={formData.current_location} onChange={handleChange} required placeholder="e.g. Los Angeles, CA" />
            </div>
            <div className="input-group">
              <label>Pickup Location</label>
              <input type="text" name="pickup_location" value={formData.pickup_location} onChange={handleChange} required placeholder="e.g. Phoenix, AZ" />
            </div>
            <div className="input-group">
              <label>Dropoff Location</label>
              <input type="text" name="dropoff_location" value={formData.dropoff_location} onChange={handleChange} required placeholder="e.g. Dallas, TX" />
            </div>
            <div className="input-group">
              <label>Current Cycle Used (Hours)</label>
              <input type="number" step="0.1" min="0" max="70" name="current_cycle_used" value={formData.current_cycle_used} onChange={handleChange} placeholder="e.g. 45" />
            </div>
            <button type="submit" disabled={loading} className="btn-primary">
              {loading ? <span className="spinner"></span> : 'Calculate Route & Generate Logs'}
            </button>
          </form>
          {error && <div className="error-alert">{error}</div>}
        </div>

        {results && (
          <div className="results-container">
            <div className="card map-card">
              <h2>Route Overview</h2>
              <div className="route-stats">
                <div className="stat">
                  <span className="label">Distance</span>
                  <span className="value">{(results.distance_meters / 1609.34).toFixed(1)} mi</span>
                </div>
                <div className="stat">
                  <span className="label">Est. Drive Time</span>
                  <span className="value">{(results.duration_seconds / 3600).toFixed(1)} hrs</span>
                </div>
              </div>
              <Map routeGeometry={results.route} waypoints={results.waypoints} />
            </div>

            <div className="card logs-card">
              <h2>Generated ELD Logs</h2>
              <div className="logs-gallery">
                {results.images.map((imgStr, i) => (
                  <div key={i} className="log-image-wrapper">
                    <img src={`data:image/png;base64,${imgStr}`} alt={`Day ${i+1} Log`} className="log-image" />
                    <div className="log-caption">Day {i+1}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

export default App
