import { apiClient } from "./client";

export interface SeverityBreakdown {
  critical: number;
  high: number;
  medium: number;
  low: number;
  info: number;
}

export interface RuleBreakdownItem {
  rule_name: string;
  count: number;
}

export interface SourceTypeBreakdownItem {
  source_type: string;
  count: number;
}

export interface TopSourceIpItem {
  source_ip: string;
  event_count: number;
}

export interface EventsOverTimePoint {
  bucket_start: string;
  count: number;
}

export interface EventsOverTimeResponse {
  bucket_minutes: number;
  since: string;
  points: EventsOverTimePoint[];
}

export async function fetchAlertsBySeverity(): Promise<SeverityBreakdown> {
  const response = await apiClient.get<SeverityBreakdown>("/api/stats/alerts-by-severity");
  return response.data;
}

export async function fetchAlertsByRule(): Promise<RuleBreakdownItem[]> {
  const response = await apiClient.get<RuleBreakdownItem[]>("/api/stats/alerts-by-rule");
  return response.data;
}

export async function fetchEventsBySourceType(): Promise<SourceTypeBreakdownItem[]> {
  const response = await apiClient.get<SourceTypeBreakdownItem[]>("/api/stats/events-by-source-type");
  return response.data;
}

export async function fetchTopSourceIps(limit = 10, hours?: number): Promise<TopSourceIpItem[]> {
  const response = await apiClient.get<TopSourceIpItem[]>("/api/stats/top-source-ips", {
    params: { limit, hours },
  });
  return response.data;
}

export async function fetchEventsOverTime(hours = 24, bucketMinutes = 60): Promise<EventsOverTimeResponse> {
  const response = await apiClient.get<EventsOverTimeResponse>("/api/stats/events-over-time", {
    params: { hours, bucket_minutes: bucketMinutes },
  });
  return response.data;
}
