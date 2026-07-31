// Fixed hue assignments — never cycled, never reused across chart types.
// Validated (CVD-safe, >=3:1 contrast) against this app's dark surface (slate-900,
// #0f172a) via the dataviz skill's palette validator.

export const SEVERITY_COLORS: Record<string, string> = {
  critical: "#d03b3b",
  high: "#ec835a",
  medium: "#fab219",
  low: "#3987e5",
  info: "#898781",
};

export const SEVERITY_ORDER = ["critical", "high", "medium", "low", "info"] as const;

export const SOURCE_TYPE_COLORS: Record<string, string> = {
  windows_event: "#3987e5",
  linux_syslog: "#d95926",
  apache_access: "#199e70",
  generic: "#c98500",
};

// Single hue for magnitude-only charts (events over time, top source IPs).
export const SEQUENTIAL_HUE = "#3987e5";

export function severityColor(severity: string): string {
  return SEVERITY_COLORS[severity] ?? SEVERITY_COLORS.info;
}

export function sourceTypeColor(sourceType: string): string {
  return SOURCE_TYPE_COLORS[sourceType] ?? "#898781";
}
