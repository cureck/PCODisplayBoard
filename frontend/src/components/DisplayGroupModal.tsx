import { Fragment, useState, useEffect } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { createDisplayGroup, updateDisplayGroup } from '../lib/api';
import type { DisplayGroup } from '../types';

interface DisplayGroupModalProps {
  isOpen: boolean;
  onClose: () => void;
  displayGroup?: DisplayGroup | null;
}

export default function DisplayGroupModal({ isOpen, onClose, displayGroup }: DisplayGroupModalProps) {
  const queryClient = useQueryClient();
  const isEditing = !!displayGroup;

  const [formData, setFormData] = useState({
    name: '',
    layout: 'grid' as 'grid' | 'list' | 'columns',
    show_photos: true,
    display_order: 0,
  });

  useEffect(() => {
    if (displayGroup) {
      setFormData({
        name: displayGroup.name,
        layout: displayGroup.layout,
        show_photos: displayGroup.show_photos,
        display_order: displayGroup.display_order,
      });
    } else {
      setFormData({
        name: '',
        layout: 'grid',
        show_photos: true,
        display_order: 0,
      });
    }
  }, [displayGroup]);

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (isEditing) {
        return updateDisplayGroup(displayGroup.id, formData);
      } else {
        return createDisplayGroup(formData);
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['display-groups'] });
      handleClose();
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (formData.name.trim()) {
      saveMutation.mutate();
    }
  };

  const handleClose = () => {
    setFormData({
      name: '',
      layout: 'grid',
      show_photos: true,
      display_order: 0,
    });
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
              <Dialog.Panel className="relative transform overflow-hidden rounded-lg bg-gray-800 px-4 pb-4 pt-5 text-left shadow-xl transition-all sm:my-8 sm:w-full sm:max-w-lg sm:p-6">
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
                    <Dialog.Title as="h3" className="text-lg font-semibold leading-6 text-gray-100">
                      {isEditing ? 'Edit Display Group' : 'Create Display Group'}
                    </Dialog.Title>

                    <form onSubmit={handleSubmit} className="mt-6">
                      <div className="space-y-4">
                        <div>
                          <label htmlFor="name" className="block text-sm font-medium text-gray-300">
                            Group Name
                          </label>
                          <input
                            type="text"
                            id="name"
                            value={formData.name}
                            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                            className="mt-1 block w-full rounded-md bg-gray-700 border-gray-600 text-gray-100 focus:border-primary-500 focus:ring-primary-500"
                            placeholder="e.g., Worship Team, Tech Team"
                            required
                          />
                        </div>

                        <div>
                          <label htmlFor="layout" className="block text-sm font-medium text-gray-300">
                            Layout
                          </label>
                          <select
                            id="layout"
                            value={formData.layout}
                            onChange={(e) => setFormData({ ...formData, layout: e.target.value as 'grid' | 'list' | 'columns' })}
                            className="mt-1 block w-full rounded-md bg-gray-700 border-gray-600 text-gray-100 focus:border-primary-500 focus:ring-primary-500"
                          >
                            <option value="grid">Grid</option>
                            <option value="list">List</option>
                            <option value="columns">Columns</option>
                          </select>
                          <p className="mt-1 text-sm text-gray-400">
                            How positions in this group will be displayed on the TV screen
                          </p>
                        </div>

                        <div>
                          <label htmlFor="display-order" className="block text-sm font-medium text-gray-300">
                            Display Order
                          </label>
                          <input
                            type="number"
                            id="display-order"
                            value={formData.display_order}
                            onChange={(e) => setFormData({ ...formData, display_order: parseInt(e.target.value) })}
                            min="0"
                            className="mt-1 block w-full rounded-md bg-gray-700 border-gray-600 text-gray-100 focus:border-primary-500 focus:ring-primary-500"
                          />
                          <p className="mt-1 text-sm text-gray-400">
                            Lower numbers appear first on the display
                          </p>
                        </div>

                        <div className="flex items-center">
                          <input
                            type="checkbox"
                            id="show-photos"
                            checked={formData.show_photos}
                            onChange={(e) => setFormData({ ...formData, show_photos: e.target.checked })}
                            className="h-4 w-4 rounded border-gray-600 bg-gray-700 text-primary-600 focus:ring-primary-500"
                          />
                          <label htmlFor="show-photos" className="ml-2 block text-sm text-gray-300">
                            Show Photos
                          </label>
                        </div>
                      </div>

                      {saveMutation.isError && (
                        <div className="mt-4 rounded-md bg-red-50 p-4">
                          <p className="text-sm text-red-800">
                            Failed to {isEditing ? 'update' : 'create'} display group. Please try again.
                          </p>
                        </div>
                      )}

                      <div className="mt-5 sm:mt-4 sm:flex sm:flex-row-reverse">
                        <button
                          type="submit"
                          disabled={!formData.name.trim() || saveMutation.isPending}
                          className="inline-flex w-full justify-center rounded-md bg-primary-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-primary-500 sm:ml-3 sm:w-auto disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                          {saveMutation.isPending ? 'Saving...' : (isEditing ? 'Update Group' : 'Create Group')}
                        </button>
                        <button
                          type="button"
                          className="mt-3 inline-flex w-full justify-center rounded-md bg-gray-700 px-3 py-2 text-sm font-semibold text-gray-100 shadow-sm ring-1 ring-inset ring-gray-600 hover:bg-gray-600 sm:mt-0 sm:w-auto"
                          onClick={handleClose}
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
