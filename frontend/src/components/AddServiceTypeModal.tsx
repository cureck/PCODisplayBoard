import { Fragment, useState, useEffect } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getAvailableServiceTypes, createServiceType } from '../lib/api';

interface AddServiceTypeModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function AddServiceTypeModal({ isOpen, onClose }: AddServiceTypeModalProps) {
  const queryClient = useQueryClient();
  const [selectedServiceType, setSelectedServiceType] = useState('');
  const [leadTimeHours, setLeadTimeHours] = useState(2);

  const { data: availableTypes, isLoading } = useQuery({
    queryKey: ['available-service-types'],
    queryFn: async () => (await getAvailableServiceTypes()).data,
    enabled: isOpen,
  });

  const createMutation = useMutation({
    mutationFn: async () => {
      const selected = availableTypes?.find((st) => st.id === selectedServiceType);
      if (!selected) throw new Error('No service type selected');

      return createServiceType({
        name: selected.name,
        pco_id: selected.id,
        is_active: true,
        lead_time_hours: leadTimeHours,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['service-types'] });
      onClose();
      setSelectedServiceType('');
      setLeadTimeHours(2);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedServiceType) {
      createMutation.mutate();
    }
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
              <Dialog.Panel className="relative transform overflow-hidden rounded-lg bg-gray-800 px-4 pb-4 pt-5 text-left shadow-xl transition-all sm:my-8 sm:w-full sm:max-w-lg sm:p-6">
                <div className="absolute right-0 top-0 pr-4 pt-4">
                  <button
                    type="button"
                    className="rounded-md bg-gray-800 text-gray-400 hover:text-gray-400"
                    onClick={onClose}
                  >
                    <span className="sr-only">Close</span>
                    <XMarkIcon className="h-6 w-6" aria-hidden="true" />
                  </button>
                </div>

                <div className="sm:flex sm:items-start">
                  <div className="mt-3 text-center sm:mt-0 sm:text-left w-full">
                    <Dialog.Title as="h3" className="text-lg font-semibold leading-6 text-gray-100">
                      Add Service Type from Planning Center
                    </Dialog.Title>

                    <form onSubmit={handleSubmit} className="mt-6">
                      <div className="space-y-4">
                        <div>
                          <label htmlFor="service-type" className="block text-sm font-medium text-gray-300">
                            Select Service Type
                          </label>
                          {isLoading ? (
                            <p className="mt-1 text-sm text-gray-400">Loading service types...</p>
                          ) : (
                            <select
                              id="service-type"
                              value={selectedServiceType}
                              onChange={(e) => setSelectedServiceType(e.target.value)}
                              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                              required
                            >
                              <option value="">Choose a service type...</option>
                              {availableTypes?.filter(st => !st.archived).map((st) => (
                                <option key={st.id} value={st.id}>
                                  {st.name}
                                </option>
                              ))}
                            </select>
                          )}
                        </div>

                        <div>
                          <label htmlFor="lead-time" className="block text-sm font-medium text-gray-300">
                            Lead Time (hours before service)
                          </label>
                          <input
                            type="number"
                            id="lead-time"
                            value={leadTimeHours}
                            onChange={(e) => setLeadTimeHours(parseInt(e.target.value))}
                            min="0"
                            max="48"
                            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                            required
                          />
                          <p className="mt-1 text-sm text-gray-400">
                            Schedule will go live this many hours before the service time
                          </p>
                        </div>
                      </div>

                      {createMutation.isError && (
                        <div className="mt-4 rounded-md bg-red-50 p-4">
                          <p className="text-sm text-red-800">
                            Failed to add service type. Please try again.
                          </p>
                        </div>
                      )}

                      <div className="mt-5 sm:mt-4 sm:flex sm:flex-row-reverse">
                        <button
                          type="submit"
                          disabled={!selectedServiceType || createMutation.isPending}
                          className="inline-flex w-full justify-center rounded-md bg-primary-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-primary-500 sm:ml-3 sm:w-auto disabled:opacity-50"
                        >
                          {createMutation.isPending ? 'Adding...' : 'Add Service Type'}
                        </button>
                        <button
                          type="button"
                          className="mt-3 inline-flex w-full justify-center rounded-md bg-gray-800 px-3 py-2 text-sm font-semibold text-gray-100 shadow-sm ring-1 ring-inset ring-gray-300 hover:bg-gray-50 sm:mt-0 sm:w-auto"
                          onClick={onClose}
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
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
