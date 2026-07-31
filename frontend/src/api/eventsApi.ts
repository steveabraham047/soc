import { apiClient } from "./client";
import type { AlertResponse } from "./alertsApi";

export interface ParsedEventResponse {
  id: number;
  source_type: string;
  event_time: string;
  host: string | null;
  source_ip: string | null;
  username: string | null;
  event_id: string | null;
  severity: string;
  message: string;
  raw_fields: Record<string, unknown>;
  occurrence_count: number;
  last_seen_at: string;
}

export interface ParsedEventListResponse {
  total: number;
  limit: number;
  offset: number;
  items: ParsedEventResponse[];
}

export interface RawLogResponse {
  id: number;
  source_type: string;
  ingestion_method: string;
  raw_content: string;
  source_filename: string | null;
  submitted_by_ip: string | null;
  parse_status: string;
  parse_error: string | null;
  received_at: string;
}

export interface EventSearchParams {
  source_type?: string;
  severity?: string;
  host?: string;
  source_ip?: string;
  username?: string;
  q?: string;
  start_time?: string;
  end_time?: string;
  limit?: number;
  offset?: number;
}

export async function searchEvents(params: EventSearchParams): Promise<ParsedEventListResponse> {
  const response = await apiClient.get<ParsedEventListResponse>("/api/events", { params });
  return response.data;
}

export async function fetchEvent(id: number): Promise<ParsedEventResponse> {
  const response = await apiClient.get<ParsedEventResponse>(`/api/events/${id}`);
  return response.data;
}

export async function fetchEventRawLogs(id: number): Promise<RawLogResponse[]> {
  const response = await apiClient.get<RawLogResponse[]>(`/api/events/${id}/raw`);
  return response.data;
}

export async function fetchEventRelatedAlerts(id: number): Promise<AlertResponse[]> {
  const response = await apiClient.get<AlertResponse[]>(`/api/events/${id}/related-alerts`);
  return response.data;
}
