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

export async function createDevice(payload: Pick<Device, 'name' | 'device_type' | 'ip_address'>): Promise<Device> {
  return readResponse<Device>(await fetch('/api/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }))
}