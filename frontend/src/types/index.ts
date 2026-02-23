// API Types
export interface ServiceType {
  id: string;
  name: string;
  pco_id: string;
  is_active: boolean;
  lead_time_hours: number;
  last_synced: string | null;
  created_at: string;
}

export interface Team {
  id: string;
  service_type_id: string;
  pco_team_id: string;
  name: string;
  display_order: number;
  is_displayed: boolean;
  created_at: string;
  positions?: Position[];  // Nested positions when fetching teams
}

export interface Position {
  id: string;
  team_id: string;
  pco_position_id: string;
  name: string;
  display_order: number;
  is_displayed: boolean;
  display_group_id: string | null;
  created_at: string;
}

export interface Schedule {
  id: string;
  service_type_id: string;
  pco_plan_id: string;
  title: string;
  service_date: string;
  live_date: string;
  is_live: boolean;
  is_manual: boolean;
  status: 'upcoming' | 'live' | 'completed' | 'archived';
  created_at: string;
  updated_at: string;
  service_type_name?: string;
}

export interface Assignment {
  id: string;
  schedule_id: string;
  position_id: string;
  person_name: string;
  person_email: string | null;
  pco_person_id: string | null;
  status: 'confirmed' | 'declined' | 'pending';
  photo_url: string | null;
  photo_updated_at: string | null;
  override_person_name: string | null;
  created_at: string;
  updated_at: string;
  position?: Position & { team?: Team };  // Nested position with team when fetching assignments
}

export interface DisplayGroup {
  id: string;
  name: string;
  display_order: number;
  layout: 'grid' | 'list' | 'columns';
  show_photos: boolean;
  created_at: string;
}

export interface DisplayPositionAssignment {
  person_name: string;
  photo_url: string | null;
  status: 'confirmed' | 'declined' | 'pending';
  acceptance_rate?: number | null;  // Percentage (0-100)
  times_scheduled?: number | null;  // Total assignments count
}

export interface DisplayPosition {
  id: string;
  name: string;
  assignments: DisplayPositionAssignment[];
}

export interface DisplayPositionGroup {
  id: string;
  name: string;
  layout: string;
  positions: DisplayPosition[];
}

export interface DisplaySchedule {
  id: string;
  title: string;
  service_type_name: string;
  service_date: string;
  is_live: boolean;
}

export interface CurrentDisplay {
  schedule: DisplaySchedule | null;
  groups: DisplayPositionGroup[];
}

export interface HealthCheck {
  status: string;
  database: string;
  pco_api: string;
  gdrive_api: string;
  last_sync: string | null;
  active_schedules: number;
  cached_photos: number;
}
