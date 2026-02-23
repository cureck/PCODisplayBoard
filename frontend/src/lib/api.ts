import axios from 'axios';
import type {
  ServiceType,
  Team,
  Position,
  Schedule,
  Assignment,
  DisplayGroup,
  CurrentDisplay,
  HealthCheck,
} from '../types';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Health
export const getHealth = () => api.get<HealthCheck>('/health');

// Service Types
export const getServiceTypes = () => api.get<ServiceType[]>('/service-types');
export const getAvailableServiceTypes = () =>
  api.get<Array<{id: string; name: string; archived: boolean}>>('/service-types/available');
export const getServiceType = (id: string) => api.get<ServiceType>(`/service-types/${id}`);
export const createServiceType = (data: Partial<ServiceType>) =>
  api.post<ServiceType>('/service-types', data);
export const updateServiceType = (id: string, data: Partial<ServiceType>) =>
  api.patch<ServiceType>(`/service-types/${id}`, data);
export const deleteServiceType = (id: string) => api.delete(`/service-types/${id}`);
export const syncServiceType = (id: string) =>
  api.post<ServiceType>(`/service-types/${id}/sync`);

// Teams
export const getTeams = (serviceTypeId: string) =>
  api.get<Team[]>(`/teams/service-types/${serviceTypeId}/teams`);
export const updateTeam = (id: string, data: Partial<Team>) =>
  api.patch<Team>(`/teams/${id}`, data);

// Positions
export const getPositions = (teamId: string) =>
  api.get<Position[]>(`/positions/teams/${teamId}/positions`);
export const updatePosition = (id: string, data: Partial<Position>) =>
  api.patch<Position>(`/positions/${id}`, data);
export const bulkUpdatePositions = (updates: any[]) =>
  api.post<Position[]>('/positions/bulk-update', { position_updates: updates });

// Schedules
export const getSchedules = (statusFilter?: string) =>
  api.get<Schedule[]>('/schedules', { params: { status_filter: statusFilter } });
export const getSchedule = (id: string) => api.get<Schedule>(`/schedules/${id}`);
export const getCurrentSchedule = () => api.get<Schedule>('/schedules/current');
export const refreshSchedules = () => api.post('/schedules/refresh');
export const activateSchedule = (id: string) =>
  api.post<Schedule>(`/schedules/${id}/activate`);
export const deactivateSchedule = (id: string) =>
  api.post<Schedule>(`/schedules/${id}/deactivate`);

// Assignments
export const getAssignments = (scheduleId: string) =>
  api.get<Assignment[]>(`/assignments/schedules/${scheduleId}/assignments`);
export const updateAssignment = (id: string, data: Partial<Assignment>) =>
  api.patch<Assignment>(`/assignments/${id}`, data);
export const setAssignmentPhoto = (id: string, photoUrl: string) =>
  api.post<Assignment>(`/assignments/${id}/photo`, { photo_url: photoUrl });

// Display Groups
export const getDisplayGroups = () => api.get<DisplayGroup[]>('/display-groups');
export const createDisplayGroup = (data: Partial<DisplayGroup>) =>
  api.post<DisplayGroup>('/display-groups', data);
export const updateDisplayGroup = (id: string, data: Partial<DisplayGroup>) =>
  api.patch<DisplayGroup>(`/display-groups/${id}`, data);
export const deleteDisplayGroup = (id: string) => api.delete(`/display-groups/${id}`);

// Display
export const getCurrentDisplay = () => api.get<CurrentDisplay>('/display/current');

// Photos
export const listAvailablePhotos = () => api.get<{count: number; photos: any[]}>('/photos-api/list');
export const syncPhotosForSchedule = (scheduleId: string) =>
  api.post<{
    message: string;
    total_assignments: number;
    matched: number;
    unmatched: number;
    results: any[];
  }>(`/photos-api/sync/${scheduleId}`);
export const syncPhotosForAllSchedules = () =>
  api.post<{
    message: string;
    schedules_processed: number;
    total_matched: number;
    total_unmatched: number;
    results: any[];
  }>('/photos-api/sync-all');

export default api;
