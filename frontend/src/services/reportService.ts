import { apiRequest } from './apiClient'

export interface ReportImagePublicInfo {
  id: string
  content_type: string
  file_size_bytes: number
  created_at: string
}

export interface PublicReport {
  id: string
  category: string
  category_name: string
  title: string
  description: string
  location_name: string | null
  latitude: number | null
  longitude: number | null
  reporter_name: string | null
  status: string
  status_name: string
  data_status: string
  has_image: boolean
  images: ReportImagePublicInfo[]
  created_at: string
  updated_at: string
}

export interface PublicReportsListResponse {
  total: number
  limit: number
  offset: number
  items: PublicReport[]
}

export function fetchPublicReports(params: {
  category?: string
  status?: string
  search?: string
  limit?: number
  offset?: number
} = {}): Promise<PublicReportsListResponse> {
  const sp = new URLSearchParams()
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== '') {
      sp.set(key === 'search' ? 'q' : key, String(val))
    }
  }
  const qs = sp.toString()
  return apiRequest<PublicReportsListResponse>(
    `/api/v1/reports/${qs ? `?${qs}` : ''}`,
  )
}
