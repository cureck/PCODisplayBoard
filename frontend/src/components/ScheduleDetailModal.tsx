import { Fragment } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getAssignments, deactivateSchedule } from '../lib/api';
import { format } from 'date-fns';
import type { Schedule } from '../types';

interface ScheduleDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  schedule: Schedule;
}

export default function ScheduleDetailModal({ isOpen, onClose, schedule }: ScheduleDetailModalProps) {
  const queryClient = useQueryClient();

  const { data: assignments, isLoading } = useQuery({
    queryKey: ['assignments', schedule.id],
    queryFn: async () => (await getAssignments(schedule.id)).data,
    enabled: isOpen,
  });

  const deactivateMutation = useMutation({
    mutationFn: () => deactivateSchedule(schedule.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      onClose();
    },
  });

  const handleDeactivate = () => {
    if (window.confirm('Are you sure you want to deactivate this schedule?')) {
      deactivateMutation.mutate();
    }
  };

  // Group assignments by team
  const groupedAssignments = assignments?.reduce((acc, assignment) => {
    const position = assignment.position;
    if (!position || !position.team) return acc;

    const teamName = position.team.name;
    if (!acc[teamName]) {
      acc[teamName] = [];
    }
    acc[teamName].push(assignment);
    return acc;
  }, {} as Record<string, typeof assignments>);

  const getStatusBadge = (status: string) => {
    const colors = {
      confirmed: 'bg-green-100 text-green-800',
      declined: 'bg-red-100 text-red-800',
      pending: 'bg-yellow-100 text-yellow-800',
    };

    return (
      <span
        className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${colors[status as keyof typeof colors] || 'bg-gray-100 text-gray-800'}`}
      >
        {status.toUpperCase()}
      </span>
    );
  };

  return (
    <Transition.Root show={isOpen} as={Fragment}>
      <Dialog as="div" className="relative z-10" onClose={onClose}>
        <Transition.Child
          as={Fragment}
          enter="ease-out duration-300"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="ease-in duration-200"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <div className="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" />
        </Transition.Child>

        <div className="fixed inset-0 z-10 overflow-y-auto">
          <div className="flex min-h-full items-end justify-center p-4 text-center sm:items-center sm:p-0">
            <Transition.Child
              as={Fragment}
              enter="ease-out duration-300"
              enterFrom="opacity-0 translate-y-4 sm:translate-y-0 sm:scale-95"
              enterTo="opacity-100 translate-y-0 sm:scale-100"
              leave="ease-in duration-200"
              leaveFrom="opacity-100 translate-y-0 sm:scale-100"
              leaveTo="opacity-0 translate-y-4 sm:translate-y-0 sm:scale-95"
            >
              <Dialog.Panel className="relative transform overflow-hidden rounded-lg bg-gray-800 px-4 pb-4 pt-5 text-left shadow-xl transition-all sm:my-8 sm:w-full sm:max-w-4xl sm:p-6">
                <div className="absolute right-0 top-0 pr-4 pt-4">
                  <button
                    type="button"
                    className="rounded-md bg-gray-800 text-gray-400 hover:text-gray-300"
                    onClick={onClose}
                  >
                    <span className="sr-only">Close</span>
                    <XMarkIcon className="h-6 w-6" aria-hidden="true" />
                  </button>
                </div>

                <div className="sm:flex sm:items-start">
                  <div className="mt-3 text-center sm:mt-0 sm:text-left w-full">
                    <Dialog.Title as="h3" className="text-lg font-semibold leading-6 text-gray-100 mb-4">
                      {schedule.title}
                    </Dialog.Title>

                    <div className="mb-6">
                      <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <span className="text-gray-400">Service Time:</span>
                          <span className="ml-2 font-medium text-gray-100">
                            {format(new Date(schedule.service_date), 'MMM d, yyyy h:mm a')}
                          </span>
                        </div>
                        <div>
                          <span className="text-gray-400">Goes Live:</span>
                          <span className="ml-2 font-medium text-gray-100">
                            {format(new Date(schedule.live_date), 'MMM d, yyyy h:mm a')}
                          </span>
                        </div>
                        <div>
                          <span className="text-gray-400">Status:</span>
                          <span className="ml-2 font-medium text-gray-100">
                            {schedule.status.toUpperCase()}
                            {schedule.is_live && ' (LIVE)'}
                            {schedule.is_manual && ' (MANUAL)'}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="mt-4">
                      {isLoading ? (
                        <p className="text-gray-400">Loading assignments...</p>
                      ) : assignments && assignments.length > 0 ? (
                        <div className="space-y-6">
                          <h4 className="font-semibold text-gray-100">Assignments</h4>

                          {groupedAssignments && Object.entries(groupedAssignments).map(([teamName, teamAssignments]) => (
                            <div key={teamName} className="border border-gray-700 rounded-lg p-4">
                              <h5 className="font-semibold text-gray-100 mb-3">{teamName}</h5>

                              <div className="space-y-2">
                                {teamAssignments.map((assignment) => (
                                  <div key={assignment.id} className="flex items-center justify-between py-2 border-b border-gray-700 last:border-0">
                                    <div className="flex items-center gap-4 flex-1">
                                      {assignment.photo_url && (
                                        <img
                                          src={assignment.photo_url}
                                          alt={assignment.person_name}
                                          className="h-10 w-10 rounded-full object-cover"
                                        />
                                      )}
                                      <div className="flex-1">
                                        <div className="font-medium text-gray-100">
                                          {assignment.override_person_name || assignment.person_name}
                                          {assignment.override_person_name && (
                                            <span className="ml-2 text-xs text-yellow-500">(Override)</span>
                                          )}
                                        </div>
                                        <div className="text-sm text-gray-400">
                                          {assignment.position?.name || 'Unknown Position'}
                                        </div>
                                      </div>
                                    </div>
                                    <div className="flex items-center gap-2">
                                      {getStatusBadge(assignment.status)}
                                    </div>
                                  </div>
                                ))}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-center py-8">
                          <p className="text-gray-400">No assignments found for this schedule</p>
                        </div>
                      )}
                    </div>

                    <div className="mt-6 sm:flex sm:flex-row-reverse gap-3">
                      {schedule.is_live && (
                        <button
                          type="button"
                          onClick={handleDeactivate}
                          disabled={deactivateMutation.isPending}
                          className="inline-flex w-full justify-center rounded-md bg-red-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-red-500 sm:w-auto disabled:opacity-50"
                        >
                          {deactivateMutation.isPending ? 'Deactivating...' : 'Deactivate Schedule'}
                        </button>
                      )}
                      <button
                        type="button"
                        className="mt-3 inline-flex w-full justify-center rounded-md bg-gray-700 px-3 py-2 text-sm font-semibold text-gray-100 shadow-sm ring-1 ring-inset ring-gray-600 hover:bg-gray-600 sm:mt-0 sm:w-auto"
                        onClick={onClose}
                      >
                        Close
                      </button>
                    </div>
                  </div>
                </div>
              </Dialog.Panel>
            </Transition.Child>
          </div>
        </div>
      </Dialog>
    </Transition.Root>
  );
}
