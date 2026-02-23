import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getSchedules, activateSchedule, deactivateSchedule, refreshSchedules, syncPhotosForAllSchedules } from '../lib/api';
import { format } from 'date-fns';
import ScheduleDetailModal from '../components/ScheduleDetailModal';
import type { Schedule } from '../types';

export default function SchedulesPage() {
  const queryClient = useQueryClient();
  const [selectedSchedule, setSelectedSchedule] = useState<Schedule | null>(null);
  const [photoSyncResults, setPhotoSyncResults] = useState<any | null>(null);
  const [showPhotoResults, setShowPhotoResults] = useState(false);

  const { data: schedules, isLoading } = useQuery({
    queryKey: ['schedules'],
    queryFn: async () => (await getSchedules()).data,
  });

  const activateMutation = useMutation({
    mutationFn: (scheduleId: string) => activateSchedule(scheduleId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      queryClient.invalidateQueries({ queryKey: ['current-display'] });
    },
  });

  const deactivateMutation = useMutation({
    mutationFn: (scheduleId: string) => deactivateSchedule(scheduleId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      queryClient.invalidateQueries({ queryKey: ['current-display'] });
    },
  });

  const refreshMutation = useMutation({
    mutationFn: () => refreshSchedules(),
    onSuccess: (response) => {
      // Show photo sync results if photos were synced
      if (response.data.photos_matched || response.data.photos_unmatched) {
        setPhotoSyncResults({
          message: `Schedules and photos synced! ${response.data.photos_matched} photos matched, ${response.data.photos_unmatched} unmatched`,
          schedules_processed: response.data.service_types_synced,
          total_matched: response.data.photos_matched,
          total_unmatched: response.data.photos_unmatched,
          results: []
        });
        setShowPhotoResults(true);
      }
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
    },
  });

  const photoSyncMutation = useMutation({
    mutationFn: () => syncPhotosForAllSchedules(),
    onSuccess: (response) => {
      setPhotoSyncResults(response.data);
      setShowPhotoResults(true);
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
    },
  });

  const getStatusBadge = (status: string, isLive: boolean) => {
    if (isLive) {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
          LIVE
        </span>
      );
    }

    const colors = {
      upcoming: 'bg-blue-100 text-blue-800',
      completed: 'bg-gray-100 text-gray-800',
      archived: 'bg-gray-100 text-gray-400',
    };

    return (
      <span
        className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${colors[status as keyof typeof colors]}`}
      >
        {status.toUpperCase()}
      </span>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-100">Schedules</h1>
          <p className="mt-2 text-gray-400">View and manage service schedules</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => photoSyncMutation.mutate()}
            disabled={photoSyncMutation.isPending}
            className="btn-secondary"
          >
            {photoSyncMutation.isPending ? 'Syncing Photos...' : 'Sync Photos'}
          </button>
          <button
            onClick={() => refreshMutation.mutate()}
            disabled={refreshMutation.isPending}
            className="btn-primary"
          >
            {refreshMutation.isPending ? 'Refreshing...' : 'Refresh from PCO'}
          </button>
        </div>
      </div>

      {/* Photo Sync Results Modal */}
      {showPhotoResults && photoSyncResults && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-gray-800 rounded-lg max-w-4xl w-full max-h-[80vh] overflow-hidden flex flex-col">
            <div className="p-6 border-b border-gray-700">
              <div className="flex justify-between items-start">
                <div>
                  <h2 className="text-2xl font-bold text-gray-100">Photo Sync Results</h2>
                  <p className="mt-2 text-gray-300">{photoSyncResults.message}</p>
                </div>
                <button
                  onClick={() => setShowPhotoResults(false)}
                  className="text-gray-400 hover:text-gray-200"
                >
                  <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
              <div className="mt-4 flex gap-6 text-sm">
                <div className="flex items-center gap-2">
                  <span className="text-gray-400">Schedules Processed:</span>
                  <span className="font-semibold text-white">{photoSyncResults.schedules_processed}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-gray-400">Matched:</span>
                  <span className="font-semibold text-green-400">{photoSyncResults.total_matched}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-gray-400">Unmatched:</span>
                  <span className="font-semibold text-yellow-400">{photoSyncResults.total_unmatched}</span>
                </div>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto p-6">
              {photoSyncResults.results && photoSyncResults.results.length > 0 ? (
                <div className="space-y-4">
                  {photoSyncResults.results.map((result: any, idx: number) => (
                    <div key={idx} className="bg-gray-700/50 rounded-lg p-4">
                      <div className="flex justify-between items-start mb-2">
                        <h3 className="font-semibold text-gray-100">{result.schedule_title}</h3>
                        <div className="flex gap-2">
                          {result.matched !== undefined && (
                            <>
                              <span className="text-sm text-green-400">✓ {result.matched}</span>
                              <span className="text-sm text-yellow-400">✗ {result.unmatched}</span>
                            </>
                          )}
                        </div>
                      </div>
                      {result.error && (
                        <p className="text-sm text-red-400">{result.error}</p>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-gray-400 text-center py-8">No schedules processed</p>
              )}
            </div>

            <div className="p-6 border-t border-gray-700">
              <button
                onClick={() => setShowPhotoResults(false)}
                className="btn-primary w-full"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}


      {selectedSchedule && (
        <ScheduleDetailModal
          isOpen={!!selectedSchedule}
          onClose={() => setSelectedSchedule(null)}
          schedule={selectedSchedule}
        />
      )}

      {isLoading ? (
        <div className="card">
          <p className="text-gray-400">Loading schedules...</p>
        </div>
      ) : schedules && schedules.length > 0 ? (
        <div className="space-y-4">
          {schedules.map((schedule) => (
            <div key={schedule.id} className="card">
              <div className="flex justify-between items-start">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className="text-xl font-semibold">{schedule.service_type_name || 'Unknown Service'}</h3>
                    {getStatusBadge(schedule.status, schedule.is_live)}
                    {schedule.is_manual && (
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                        MANUAL
                      </span>
                    )}
                  </div>
                  {schedule.title && schedule.title !== 'Untitled' && (
                    <p className="text-gray-400 text-sm mb-2">{schedule.title}</p>
                  )}
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="text-gray-400">Service Time:</span>
                      <span className="ml-2 font-medium">
                        {format(new Date(schedule.service_date), 'MMM d, yyyy h:mm a')}
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-400">Goes Live:</span>
                      <span className="ml-2 font-medium">
                        {format(new Date(schedule.live_date), 'MMM d, yyyy h:mm a')}
                      </span>
                    </div>
                  </div>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => setSelectedSchedule(schedule)}
                    className="btn-secondary text-sm"
                  >
                    View Details
                  </button>
                  {schedule.is_live ? (
                    <button
                      onClick={() => deactivateMutation.mutate(schedule.id)}
                      disabled={deactivateMutation.isPending}
                      className="bg-yellow-600 hover:bg-yellow-700 text-white px-4 py-2 rounded-lg text-sm font-semibold transition-colors disabled:opacity-50"
                    >
                      Deactivate
                    </button>
                  ) : (schedule.status === 'upcoming' || schedule.is_manual) && (
                    <button
                      onClick={() => activateMutation.mutate(schedule.id)}
                      disabled={activateMutation.isPending}
                      className="btn-primary text-sm"
                    >
                      Activate
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="card text-center py-12">
          <p className="text-gray-400 mb-4">No schedules found</p>
          <button
            onClick={() => refreshMutation.mutate()}
            className="btn-primary"
          >
            Sync from Planning Center
          </button>
        </div>
      )}
    </div>
  );
}
