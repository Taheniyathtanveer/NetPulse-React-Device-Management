import { useDeferredValue, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import {
  Activity,
  Check,
  ChevronDown,
  CircleAlert,
  Cpu,
  LoaderCircle,
  Plus,
  Router,
  Search,
  Server,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import { createDevice, getAnalytics, getDevices, type Device, type DeviceAnalytics, type DeviceType } from './api'
import './App.css'

const deviceTypes: DeviceType[] = ['router', 'switch', 'server']

function App() {
  const [inventory, setInventory] = useState<Device[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [deviceType, setDeviceType] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState('')
  const deferredSearch = useDeferredValue(search)

  useEffect(() => {
    const controller = new AbortController()
    setAnalyticsLoading(true)
    setAnalyticsError('')
    getAnalytics(controller.signal)
      .then(setAnalytics)
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) setAnalyticsError(cause instanceof Error ? cause.message : 'Unable to load analytics.')
      })
      .finally(() => { if (!controller.signal.aborted) setAnalyticsLoading(false) })
    return () => controller.abort()
  }, [refreshKey])

  useEffect(() => {
    const controller = new AbortController()

    Promise.all([
      getDevices({ search: deferredSearch, status, deviceType }, controller.signal),
      getDevices({}, controller.signal),
    ])
      .then(([filteredDevices, fullInventory]) => {
        setDevices(filteredDevices)
        setInventory(fullInventory)
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setError(cause instanceof Error ? cause.message : 'Unable to load devices.')
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })

    return () => controller.abort()
  }, [deferredSearch, status, deviceType, refreshKey])

  const hasFilters = Boolean(search || status || deviceType)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formData = new FormData(event.currentTarget)
    setSubmitting(true)
    setFormError('')
    setNotice('')

    try {
      await createDevice({
        name: String(formData.get('name')).trim(),
        device_type: String(formData.get('device_type')) as DeviceType,
        ip_address: String(formData.get('ip_address')).trim(),
      })
      setDialogOpen(false)
      setNotice('Device registered and added to inventory.')
      setLoading(true)
      setError('')
      setRefreshKey((key) => key + 1)
    } catch (cause) {
      setFormError(cause instanceof Error ? cause.message : 'Unable to register device.')
    } finally {
      setSubmitting(false)
    }
  }

  function clearFilters() {
    setLoading(true)
    setError('')
    setSearch('')
    setStatus('')
    setDeviceType('')
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#inventory" aria-label="NetPulse home">
          <span className="brand-mark"><Activity size={19} strokeWidth={2.5} /></span>
          <span>netpulse<span className="brand-period">.</span></span>
        </a>
        <div className="sidebar-caption">WORKSPACE</div>
        <a className="nav-item nav-item-active" href="#inventory">
          <Cpu size={17} />
          <span>Devices</span>
          <span className="nav-count">{inventory.length}</span>
        </a>
        <div className="sidebar-bottom">
          <span className="connection-dot" />
          <span>API connected</span>
          <span className="connection-label">LOCAL</span>
        </div>
      </aside>

      <main className="main-content" id="inventory">
        <header className="topbar">
          <div className="breadcrumb"><span>Workspace</span><span className="breadcrumb-slash">/</span><strong>Devices</strong></div>
          <div className="topbar-right"><span className="topbar-date">NETWORK OPERATIONS</span><span className="avatar">NP</span></div>
        </header>

        <section className="page-content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">DEVICE MANAGEMENT <span>·</span> LIVE INVENTORY</p>
              <h1>Network devices</h1>
              <p className="heading-subtitle">Monitor and manage the devices across your network.</p>
            </div>
            <button className="primary-button" onClick={() => { setFormError(''); setDialogOpen(true) }}>
              <Plus size={17} strokeWidth={2.5} />
              <span>Add device</span>
            </button>
          </div>

          <div className="summary-grid" aria-label="Full inventory summary">
            <SummaryTile label="Total devices" value={!analyticsError && analytics ? analytics.total_devices : null} icon={<Cpu size={18} />} tone="ink" />
            <SummaryTile label="Online" value={!analyticsError && analytics ? analytics.online_devices : null} icon={<Activity size={18} />} tone="green" detail="Operational" />
            <SummaryTile label="Offline" value={!analyticsError && analytics ? analytics.offline_devices : null} icon={<CircleAlert size={18} />} tone="orange" detail="Needs attention" />
          </div>

          <section className="analytics-section" aria-labelledby="device-analytics-title">
            <div className="analytics-heading"><div><h2 id="device-analytics-title">Device analytics</h2><p>Distribution by type and status</p></div><div className="analytics-legend"><span className="legend-online" />Online <span className="legend-offline" />Offline</div></div>
            {analyticsLoading ? <p className="analytics-state" role="status">Loading analytics...</p> : analyticsError ? <p className="analytics-error" role="alert">{analyticsError}</p> : analytics && (
              analytics.total_devices === 0 ? <p className="analytics-state">No devices registered yet.</p> :
                <div className="distribution-list">{deviceTypes.map((type) => {
                  const counts = analytics.counts_by_type[type] ?? { online: 0, offline: 0 }
                  const total = counts.online + counts.offline
                  const maxTotal = Math.max(...deviceTypes.map((item) => {
                    const group = analytics.counts_by_type[item]
                    return group ? group.online + group.offline : 0
                  }), 1)
                  return <div className="distribution-row" key={type}><span className="distribution-name">{capitalize(type)}</span><div className="distribution-track" aria-label={`${capitalize(type)}: ${counts.online} online, ${counts.offline} offline`}><span className="bar-online" style={{ width: `${counts.online / maxTotal * 100}%` }} /><span className="bar-offline" style={{ width: `${counts.offline / maxTotal * 100}%` }} /></div><span className="distribution-count">{counts.online} / {counts.offline} <span>({total})</span></span></div>
                })}</div>
            )}
          </section>

          <section className="analytics-section" aria-labelledby="alert-analytics-title">
            <div className="analytics-heading"><div><h2 id="alert-analytics-title">Alert analytics</h2><p>Repeated alerts and latest events</p></div></div>
            {analyticsLoading ? <p className="analytics-state" role="status">Loading alerts...</p> : analyticsError ? <p className="analytics-error" role="alert">{analyticsError}</p> : analytics && <>
              <div className="alert-totals"><div><span>Total alerts</span><strong>{analytics.total_alerts}</strong></div><div><span>Devices with repeated alerts</span><strong>{analytics.repeated_alert_devices.length}</strong></div></div>
              <div className="alert-columns"><div className="alert-group"><h3>Repeated-alert devices</h3>{analytics.repeated_alert_devices.length ? <div className="alert-table-wrap"><table className="alert-table"><thead><tr><th>DEVICE</th><th>ALERTS</th></tr></thead><tbody>{analytics.repeated_alert_devices.map((device) => <tr key={device.device_id}><td>{device.device_name}</td><td>{device.alert_count}</td></tr>)}</tbody></table></div> : <p className="analytics-state">No repeated alerts.</p>}</div>
              <div className="alert-group"><h3>Latest alerts</h3>{analytics.latest_alerts.length ? <div className="latest-alerts">{analytics.latest_alerts.map((alert) => <article className="latest-alert" key={alert.id}><div><strong>{alert.device_name}</strong><time>{alert.created_at}</time></div><p>{alert.message}</p></article>)}</div> : <p className="analytics-state">No alerts recorded.</p>}</div></div>
            </>}
          </section>

          <section className="inventory-panel" aria-labelledby="inventory-title">
            <div className="panel-heading">
              <div>
                <h2 id="inventory-title">Inventory</h2>
                <p>{hasFilters ? `${devices.length} matching ${devices.length === 1 ? 'device' : 'devices'}` : `${inventory.length} registered devices`}</p>
              </div>
              <div className="panel-live"><span className="connection-dot" /> Live inventory</div>
            </div>

            <div className="toolbar">
              <label className="search-box">
                <Search size={17} aria-hidden="true" />
                <input
                  type="search"
                  placeholder="Search name or IP address"
                  value={search}
                  onChange={(event) => { setLoading(true); setError(''); setSearch(event.target.value) }}
                  aria-label="Search devices by name or IP address"
                />
                <kbd>/</kbd>
              </label>
              <div className="select-wrap">
                <SlidersHorizontal size={15} aria-hidden="true" />
                <select aria-label="Filter by status" value={status} onChange={(event) => { setLoading(true); setError(''); setStatus(event.target.value) }}>
                  <option value="">All statuses</option>
                  <option value="online">Online</option>
                  <option value="offline">Offline</option>
                </select>
                <ChevronDown size={14} className="select-chevron" aria-hidden="true" />
              </div>
              <div className="select-wrap type-filter">
                <select aria-label="Filter by device type" value={deviceType} onChange={(event) => { setLoading(true); setError(''); setDeviceType(event.target.value) }}>
                  <option value="">All device types</option>
                  {deviceTypes.map((type) => <option key={type} value={type}>{capitalize(type)}</option>)}
                </select>
                <ChevronDown size={14} className="select-chevron" aria-hidden="true" />
              </div>
              <button className="clear-button" onClick={clearFilters} disabled={!hasFilters}>Clear filters</button>
            </div>

            {notice && <div className="notice" role="status"><Check size={16} />{notice}<button onClick={() => setNotice('')} aria-label="Dismiss message"><X size={15} /></button></div>}
            {error && <div className="error-banner" role="alert"><CircleAlert size={17} /><span>{error} Check that the FastAPI server is running.</span></div>}

            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>DEVICE</th><th>TYPE</th><th>IP ADDRESS</th><th>STATUS</th><th>ADDED</th></tr>
                </thead>
                <tbody>
                  {loading && <tr><td className="table-state" colSpan={5}><LoaderCircle className="spin" size={19} />Loading inventory</td></tr>}
                  {!loading && !error && devices.map((device, index) => (
                    <tr className="device-row" key={device.id} style={{ animationDelay: `${Math.min(index, 8) * 35}ms` }}>
                      <td data-label="DEVICE"><span className={`device-icon type-${device.device_type}`}><DeviceIcon type={device.device_type} /></span><span className="device-name">{device.name}</span></td>
                      <td data-label="TYPE"><span className="type-label">{capitalize(device.device_type)}</span></td>
                      <td data-label="IP ADDRESS"><span className="ip-address">{device.ip_address}</span></td>
                      <td data-label="STATUS"><span className={`status-pill status-${device.status}`}><span />{capitalize(device.status)}</span></td>
                      <td data-label="ADDED"><span className="date-label">{new Date(device.created_at).toLocaleDateString(undefined, { day: '2-digit', month: 'short', year: 'numeric' })}</span></td>
                    </tr>
                  ))}
                  {!loading && !error && devices.length === 0 && (
                    <tr><td colSpan={5}>
                      <div className="empty-state">
                        <div className="empty-icon"><Search size={21} /></div>
                        <h3>{hasFilters ? 'No devices match these filters' : 'No devices registered yet'}</h3>
                        <p>{hasFilters ? 'Try another search or clear the selected filters.' : 'Add a device to start building your network inventory.'}</p>
                        {hasFilters ? <button className="text-button" onClick={clearFilters}>Clear filters</button> : <button className="text-button" onClick={() => setDialogOpen(true)}>Register your first device</button>}
                      </div>
                    </td></tr>
                  )}
                </tbody>
              </table>
            </div>
            <footer className="table-footer"><span>Showing <strong>{devices.length}</strong> of <strong>{inventory.length}</strong> devices</span><span className="footer-stamp"><span /> SYNCED WITH SQLITE</span></footer>
          </section>
          <footer className="page-footer"><span>NETPULSE OPERATIONS</span><span>DEVICE INVENTORY <span className="footer-dot">·</span> 01</span></footer>
        </section>
      </main>

      {dialogOpen && (
        <div className="dialog-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget && !submitting) setDialogOpen(false) }}>
          <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title">
            <div className="dialog-heading">
              <div><p className="eyebrow">INVENTORY ENTRY</p><h2 id="dialog-title">Add a device</h2></div>
              <button className="icon-button" onClick={() => setDialogOpen(false)} disabled={submitting} aria-label="Close dialog"><X size={19} /></button>
            </div>
            <p className="dialog-description">Register a device to make it visible in your network inventory.</p>
            <form onSubmit={handleSubmit}>
              <label className="form-field"><span>Device name</span><input name="name" placeholder="e.g. Chennai-Edge-Router" minLength={2} maxLength={80} required autoFocus /></label>
              <label className="form-field"><span>Device type</span><select name="device_type" defaultValue="" required><option value="" disabled>Select a type</option>{deviceTypes.map((type) => <option key={type} value={type}>{capitalize(type)}</option>)}</select><ChevronDown className="form-chevron" size={15} /></label>
              <label className="form-field"><span>IP address</span><input name="ip_address" type="text" inputMode="decimal" placeholder="192.168.80.10" required /></label>
              <p className="form-note">New devices are registered with an online status. Device IDs are assigned automatically.</p>
              {formError && <div className="form-error" role="alert"><CircleAlert size={16} />{formError}</div>}
              <div className="dialog-actions"><button className="secondary-button" type="button" disabled={submitting} onClick={() => setDialogOpen(false)}>Cancel</button><button className="primary-button" type="submit" disabled={submitting}>{submitting ? <LoaderCircle className="spin" size={16} /> : <Plus size={17} />}<span>{submitting ? 'Registering…' : 'Register device'}</span></button></div>
            </form>
          </section>
        </div>
      )}
    </div>
  )
}

function SummaryTile({ label, value, icon, tone, detail }: { label: string; value: number | null; icon: ReactNode; tone: string; detail?: string }) {
  return <article className={`summary-tile tile-${tone}`}><div className="tile-top"><span>{label}</span><span className="tile-icon">{icon}</span></div><div className="tile-value">{value === null ? '--' : value.toString().padStart(2, '0')}</div><div className="tile-detail">{detail || 'Across all locations'}</div></article>
}

function DeviceIcon({ type }: { type: DeviceType }) {
  if (type === 'router') return <Router size={17} />
  if (type === 'server') return <Server size={17} />
  return <Cpu size={17} />
}

function capitalize(value: string) {
  return value.charAt(0).toUpperCase() + value.slice(1)
}

export default App