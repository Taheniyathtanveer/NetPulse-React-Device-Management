export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export interface Device {
  id: number
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
  created_at: string
}

export interface DeviceAnalytics {
  total_devices: number
  online_devices: number
  offline_devices: number
  counts_by_type: Partial<Record<DeviceType, Record<DeviceStatus, number>>>
  counts_by_status: Record<DeviceStatus, number>
  total_alerts: number
  alerts_per_device: AlertCount[]
  repeated_alert_devices: AlertCount[]
  latest_alerts: LatestAlert[]
}

export interface AlertCount {
  device_id: number
  device_name: string
  alert_count: number
}

export interface LatestAlert {
  id: number
  device_id: number
  device_name: string
  message: string
  created_at: string
}

interface DeviceFilters {
  search?: string
  status?: string
  deviceType?: string
}

async function readResponse<T>(response: Response): Promise<T> {
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = body?.detail
    const message = typeof detail === 'string'
      ? detail
      : Array.isArray(detail)
        ? detail.map((item: { msg?: string }) => item.msg).join('. ')
        : 'Request failed. Please try again.'
    throw new Error(message)
  }
  return body as T
}

export async function getDevices(filters: DeviceFilters = {}, signal?: AbortSignal): Promise<Device[]> {
  const parameters = new URLSearchParams()
  if (filters.search?.trim()) parameters.set('search', filters.search.trim())
  if (filters.status) parameters.set('status', filters.status)
  if (filters.deviceType) parameters.set('device_type', filters.deviceType)
  const query = parameters.size ? `?${parameters.toString()}` : ''
  return readResponse<Device[]>(await fetch(`/api/devices${query}`, { signal }))
}

export async function getAnalytics(signal?: AbortSignal): Promise<DeviceAnalytics> {
  return readResponse<DeviceAnalytics>(await fetch('/api/analytics/devices', { signal }))
}

export async function createDevice(payload: Pick<Device, 'name' | 'device_type' | 'ip_address'>): Promise<Device> {
  return readResponse<Device>(await fetch('/api/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }))
}