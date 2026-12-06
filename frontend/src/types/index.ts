export type PriorityLevel = "critical" | "high" | "medium" | "low" | "unknown";

export interface Incident {
  id: string;
  category: string;
  priority: PriorityLevel;
  status: string;
  verification_required: boolean;
  confidence: number;
  reason: string;
  people_count: number | null;
  injuries_reported: boolean | null;
  injuries_count: number | null;
  injuries_details: string | null;
  resources_needed: string[];
  location_raw: string | null;
  location_normalized: string | null;
  latitude: number | null;
  longitude: number | null;
  location_verified: boolean;
  ai_unavailable: boolean;
  created_at: string;
  updated_at: string;
  original_message: string | null;
  masked_message: string | null;
  language: string;
  report_count?: number;
}

export interface AnalyticsOverview {
  total_reports: number;
  critical_incidents: number;
  high_priority: number;
  pending_verification: number;
  confirmed_incidents: number;
  rejected_reports: number;
  active_resource_suggestions: number;
  by_category: Record<string, number>;
  by_priority: Record<string, number>;
}

export interface ResourceSuggestion {
  id: number;
  incident_id: string;
  resource_type: string;
  priority: string;
  confidence: number;
  reason: string;
  created_at: string;
}

export interface TrustMetrics {
  evaluated_cases: number;
  ground_truth_available: boolean;
  metrics: {
    language_detection_accuracy: number;
    urgency_classification_accuracy: number;
    verification_flag_accuracy: number;
  } | null;
  operational_breakdown?: {
    human_reviewed_reports: number;
    unreviewed_predictions: number;
  };
  note?: string;
}
