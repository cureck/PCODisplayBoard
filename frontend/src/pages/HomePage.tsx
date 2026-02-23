import { useQuery } from '@tanstack/react-query';
import { getHealth, getCurrentSchedule } from '../lib/api';
import { format } from 'date-fns';

export default function HomePage() {
  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: async () => (await getHealth()).data,
    refetchInterval: 30000,
  });

  const { data: currentSchedule } = useQuery({
    queryKey: ['current-schedule'],
    queryFn: async () => (await getCurrentSchedule()).data,
    refetchInterval: 60000,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-100">Service Roster Display</h1>
        <p className="mt-2 text-gray-400">
          Manage church service team rosters with live photos from Planning Center Online
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="card">
          <h3 className="text-lg font-semibold mb-2">System Status</h3>
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-gray-400">Status</span>
              <span
                className={`font-medium ${
                  health?.status === 'healthy'
                    ? 'text-green-600'
                    : health?.status === 'degraded'
                    ? 'text-yellow-600'
                    : 'text-red-600'
                }`}
              >
                {health?.status || 'Loading...'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Database</span>
              <span className="font-medium">{health?.database || 'N/A'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">PCO API</span>
              <span className="font-medium">{health?.pco_api || 'N/A'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Google Drive</span>
              <span className="font-medium">{health?.gdrive_api || 'N/A'}</span>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="text-lg font-semibold mb-2">Statistics</h3>
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-gray-400">Active Schedules</span>
              <span className="font-medium">{health?.active_schedules || 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Cached Photos</span>
              <span className="font-medium">{health?.cached_photos || 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Last Sync</span>
              <span className="font-medium text-sm">
                {health?.last_sync
                  ? format(new Date(health.last_sync), 'MMM d, h:mm a')
                  : 'Never'}
              </span>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="text-lg font-semibold mb-2">Current Schedule</h3>
          {currentSchedule ? (
            <div className="space-y-2">
              <div>
                <span className="text-sm text-gray-400">Title</span>
                <p className="font-medium">{currentSchedule.title}</p>
              </div>
              <div>
                <span className="text-sm text-gray-400">Service Date</span>
                <p className="font-medium">
                  {format(new Date(currentSchedule.service_date), 'MMM d, yyyy h:mm a')}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                  LIVE
                </span>
              </div>
            </div>
          ) : (
            <p className="text-gray-400">No active schedule</p>
          )}
        </div>
      </div>

      <div className="card">
        <h2 className="text-xl font-semibold mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <a href="/config" className="btn-primary text-center">
            Configure Service Types
          </a>
          <a href="/schedules" className="btn-primary text-center">
            View Schedules
          </a>
          <a href="/display" target="_blank" className="btn-secondary text-center">
            Open TV Display
          </a>
          <button className="btn-secondary" onClick={() => window.location.reload()}>
            Refresh Data
          </button>
        </div>
      </div>
    </div>
  );
}
