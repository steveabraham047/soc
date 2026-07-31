import { apiClient } from "./client";
import type { ParsedEventResponse } from "./eventsApi";

export interface AlertResponse {
  id: number;
  rule_name: string;
  group_key: string;
  title: string;
  description: string;
  severity: string;
  source_ip: string | null;
  username: string | null;
  host: string | null;
  matched_event_count: number;
  first_triggered_at: string;
  last_triggered_at: string;
}

export interface AlertListResponse {
  total: number;
  limit: number;
  offset: number;
  items: AlertResponse[];
}

export interface AlertSearchParams {
  rule_name?: string;
  severity?: string;
  source_ip?: string;
  limit?: number;
  offset?: number;
}

export async function searchAlerts(params: AlertSearchParams): Promise<AlertListResponse> {
  const response = await apiClient.get<AlertListResponse>("/api/alerts", { params });
  return response.data;
}

export async function fetchAlert(id: number): Promise<AlertResponse> {
  const response = await apiClient.get<AlertResponse>(`/api/alerts/${id}`);
  return response.data;
}

export async function fetchAlertEvents(id: number): Promise<ParsedEventResponse[]> {
  const response = await apiClient.get<ParsedEventResponse[]>(`/api/alerts/${id}/events`);
  return response.data;
}
