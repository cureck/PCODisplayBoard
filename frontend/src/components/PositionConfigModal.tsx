import { Fragment, useState, useEffect } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getTeams, getDisplayGroups, bulkUpdatePositions } from '../lib/api';
import type { ServiceType, Team, Position, DisplayGroup } from '../types';

interface PositionConfigModalProps {
  isOpen: boolean;
  onClose: () => void;
  serviceType: ServiceType;
}

interface PositionUpdate {
  id: string;
  is_displayed: boolean;
  display_group_id: string | null;
}

export default function PositionConfigModal({ isOpen, onClose, serviceType }: PositionConfigModalProps) {
  const queryClient = useQueryClient();
  const [positionUpdates, setPositionUpdates] = useState<Map<string, PositionUpdate>>(new Map());

  const { data: teams, isLoading: loadingTeams } = useQuery({
    queryKey: ['teams', serviceType.id],
    queryFn: async () => (await getTeams(serviceType.id)).data,
    enabled: isOpen,
  });

  const { data: displayGroups } = useQuery({
    queryKey: ['display-groups'],
    queryFn: async () => (await getDisplayGroups()).data,
    enabled: isOpen,
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      const updates = Array.from(positionUpdates.values());
      return bulkUpdatePositions(updates);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['teams'] });
      setPositionUpdates(new Map());
      onClose();
    },
  });

  const handleToggleDisplay = (position: Position) => {
    const update = positionUpdates.get(position.id) || {
      id: position.id,
      is_displayed: position.is_displayed,
      display_group_id: position.display_group_id || null,
    };

    setPositionUpdates(
      new Map(positionUpdates.set(position.id, {
        ...update,
        is_displayed: !update.is_displayed,
      }))
    );
  };

  const handleGroupChange = (position: Position, displayGroupId: string) => {
    const update = positionUpdates.get(position.id) || {
      id: position.id,
      is_displayed: position.is_displayed,
      display_group_id: position.display_group_id || null,
    };

    setPositionUpdates(
      new Map(positionUpdates.set(position.id, {
        ...update,
        display_group_id: displayGroupId || null,
      }))
    );
  };

  const getPositionValue = (position: Position, field: 'is_displayed' | 'display_group_id') => {
    const update = positionUpdates.get(position.id);
    return update ? update[field] : position[field];
  };

  const handleSave = () => {
    if (positionUpdates.size > 0) {
      saveMutation.mutate();
    }
  };

  const handleClose = () => {
    setPositionUpdates(new Map());
    onClose();
  };

  return (
    <Transition.Root show={isOpen} as={Fragment}>
      <Dialog as="div" className="relative z-10" onClose={handleClose}>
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
                    onClick={handleClose}
                  >
                    <span className="sr-only">Close</span>
                    <XMarkIcon className="h-6 w-6" aria-hidden="true" />
                  </button>
                </div>

                <div className="sm:flex sm:items-start">
                  <div className="mt-3 text-center sm:mt-0 sm:text-left w-full">
                    <Dialog.Title as="h3" className="text-lg font-semibold leading-6 text-gray-100 mb-4">
                      Configure Positions - {serviceType.name}
                    </Dialog.Title>

                    <div className="mt-4">
                      {loadingTeams ? (
                        <p className="text-gray-400">Loading teams and positions...</p>
                      ) : teams && teams.length > 0 ? (
                        <div className="space-y-6">
                          {teams.map((team: Team) => (
                            <div key={team.id} className="border border-gray-700 rounded-lg p-4">
                              <h4 className="font-semibold text-gray-100 mb-3">{team.name}</h4>

                              {team.positions && team.positions.length > 0 ? (
                                <div className="space-y-2">
                                  <div className="grid grid-cols-12 gap-4 text-sm font-medium text-gray-400 pb-2 border-b border-gray-700">
                                    <div className="col-span-1">Display</div>
                                    <div className="col-span-5">Position Name</div>
                                    <div className="col-span-6">Display Group</div>
                                  </div>

                                  {team.positions.map((position: Position) => (
                                    <div key={position.id} className="grid grid-cols-12 gap-4 items-center py-2">
                                      <div className="col-span-1">
                                        <input
                                          type="checkbox"
                                          checked={getPositionValue(position, 'is_displayed') as boolean}
                                          onChange={() => handleToggleDisplay(position)}
                                          className="h-4 w-4 rounded border-gray-600 bg-gray-700 text-primary-600 focus:ring-primary-500"
                                        />
                                      </div>
                                      <div className="col-span-5">
                                        <span className="text-gray-100">{position.name}</span>
                                      </div>
                                      <div className="col-span-6">
                                        <select
                                          value={getPositionValue(position, 'display_group_id') as string || ''}
                                          onChange={(e) => handleGroupChange(position, e.target.value)}
                                          disabled={!getPositionValue(position, 'is_displayed')}
                                          className="block w-full rounded-md bg-gray-700 border-gray-600 text-gray-100 focus:border-primary-500 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed"
                                        >
                                          <option value="">No Group</option>
                                          {displayGroups?.map((group: DisplayGroup) => (
                                            <option key={group.id} value={group.id}>
                                              {group.name}
                                            </option>
                                          ))}
                                        </select>
                                      </div>
                                    </div>
                                  ))}
                                </div>
                              ) : (
                                <p className="text-gray-400 text-sm">No positions found for this team</p>
                              )}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-center py-8">
                          <p className="text-gray-400">No teams found. Click "Sync" to fetch teams and positions from Planning Center.</p>
                        </div>
                      )}
                    </div>

                    {saveMutation.isError && (
                      <div className="mt-4 rounded-md bg-red-50 p-4">
                        <p className="text-sm text-red-800">
                          Failed to save changes. Please try again.
                        </p>
                      </div>
                    )}

                    <div className="mt-6 sm:flex sm:flex-row-reverse gap-3">
                      <button
                        type="button"
                        onClick={handleSave}
                        disabled={positionUpdates.size === 0 || saveMutation.isPending}
                        className="inline-flex w-full justify-center rounded-md bg-primary-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-primary-500 sm:w-auto disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        {saveMutation.isPending ? 'Saving...' : `Save Changes${positionUpdates.size > 0 ? ` (${positionUpdates.size})` : ''}`}
                      </button>
                      <button
                        type="button"
                        className="mt-3 inline-flex w-full justify-center rounded-md bg-gray-700 px-3 py-2 text-sm font-semibold text-gray-100 shadow-sm ring-1 ring-inset ring-gray-600 hover:bg-gray-600 sm:mt-0 sm:w-auto"
                        onClick={handleClose}
                      >
                        Cancel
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
