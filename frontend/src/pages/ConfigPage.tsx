import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getServiceTypes, getDisplayGroups, syncServiceType, deleteServiceType, deleteDisplayGroup } from '../lib/api';
import AddServiceTypeModal from '../components/AddServiceTypeModal';
import PositionConfigModal from '../components/PositionConfigModal';
import DisplayGroupModal from '../components/DisplayGroupModal';
import type { ServiceType, DisplayGroup } from '../types';

export default function ConfigPage() {
  const queryClient = useQueryClient();
  const [showAddModal, setShowAddModal] = useState(false);
  const [configServiceType, setConfigServiceType] = useState<ServiceType | null>(null);
  const [showGroupModal, setShowGroupModal] = useState(false);
  const [editingGroup, setEditingGroup] = useState<DisplayGroup | null>(null);

  const { data: serviceTypes, isLoading: loadingServiceTypes } = useQuery({
    queryKey: ['service-types'],
    queryFn: async () => (await getServiceTypes()).data,
  });

  const { data: displayGroups, isLoading: loadingGroups } = useQuery({
    queryKey: ['display-groups'],
    queryFn: async () => (await getDisplayGroups()).data,
  });

  const syncMutation = useMutation({
    mutationFn: (id: string) => syncServiceType(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['service-types'] });
    },
  });

  const deleteServiceTypeMutation = useMutation({
    mutationFn: (id: string) => deleteServiceType(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['service-types'] });
    },
  });

  const deleteGroupMutation = useMutation({
    mutationFn: (id: string) => deleteDisplayGroup(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['display-groups'] });
    },
  });

  const handleDeleteServiceType = (serviceType: ServiceType) => {
    if (window.confirm(`Are you sure you want to delete "${serviceType.name}"? This will also delete all associated teams, positions, schedules, and assignments.`)) {
      deleteServiceTypeMutation.mutate(serviceType.id);
    }
  };

  const handleCreateGroup = () => {
    setEditingGroup(null);
    setShowGroupModal(true);
  };

  const handleEditGroup = (group: DisplayGroup) => {
    setEditingGroup(group);
    setShowGroupModal(true);
  };

  const handleDeleteGroup = (group: DisplayGroup) => {
    if (window.confirm(`Are you sure you want to delete "${group.name}"?`)) {
      deleteGroupMutation.mutate(group.id);
    }
  };

  const handleCloseGroupModal = () => {
    setShowGroupModal(false);
    setEditingGroup(null);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-100">Configuration</h1>
        <p className="mt-2 text-gray-400">
          Configure service types, teams, positions, and display groups
        </p>
      </div>

      <AddServiceTypeModal isOpen={showAddModal} onClose={() => setShowAddModal(false)} />

      {configServiceType && (
        <PositionConfigModal
          isOpen={!!configServiceType}
          onClose={() => setConfigServiceType(null)}
          serviceType={configServiceType}
        />
      )}

      <DisplayGroupModal
        isOpen={showGroupModal}
        onClose={handleCloseGroupModal}
        displayGroup={editingGroup}
      />

      <div className="card">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-semibold">Service Types</h2>
          <button onClick={() => setShowAddModal(true)} className="btn-primary">
            Add Service Type
          </button>
        </div>

        {loadingServiceTypes ? (
          <p className="text-gray-400">Loading...</p>
        ) : serviceTypes && serviceTypes.length > 0 ? (
          <div className="space-y-4">
            {serviceTypes.map((serviceType) => (
              <div
                key={serviceType.id}
                className="border border-gray-200 rounded-lg p-4 hover:border-primary-300 transition-colors"
              >
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="font-semibold text-lg">{serviceType.name}</h3>
                    <p className="text-sm text-gray-400 mt-1">
                      Lead Time: {serviceType.lead_time_hours} hours
                    </p>
                    {serviceType.last_synced && (
                      <p className="text-sm text-gray-400 mt-1">
                        Last Synced: {new Date(serviceType.last_synced).toLocaleString()}
                      </p>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => setConfigServiceType(serviceType)}
                      className="btn-secondary text-sm"
                    >
                      Configure
                    </button>
                    <button
                      onClick={() => syncMutation.mutate(serviceType.id)}
                      disabled={syncMutation.isPending}
                      className="btn-primary text-sm disabled:opacity-50"
                    >
                      {syncMutation.isPending ? 'Syncing...' : 'Sync'}
                    </button>
                    <button
                      onClick={() => handleDeleteServiceType(serviceType)}
                      disabled={deleteServiceTypeMutation.isPending}
                      className="text-red-600 hover:text-red-800 text-sm disabled:opacity-50 px-3 py-2 font-semibold"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <p className="text-gray-400 mb-4">No service types configured</p>
            <button onClick={() => setShowAddModal(true)} className="btn-primary">
              Add Your First Service Type
            </button>
          </div>
        )}
      </div>

      <div className="card">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-semibold">Display Groups</h2>
          <button onClick={handleCreateGroup} className="btn-primary">
            Create Group
          </button>
        </div>

        {loadingGroups ? (
          <p className="text-gray-400">Loading...</p>
        ) : displayGroups && displayGroups.length > 0 ? (
          <div className="space-y-3">
            {displayGroups.map((group) => (
              <div
                key={group.id}
                className="border border-gray-200 rounded-lg p-4 hover:border-primary-300 transition-colors"
              >
                <div className="flex justify-between items-center">
                  <div>
                    <h3 className="font-semibold">{group.name}</h3>
                    <p className="text-sm text-gray-400 mt-1">
                      Layout: {group.layout} | Photos: {group.show_photos ? 'Enabled' : 'Disabled'}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleEditGroup(group)}
                      className="btn-secondary text-sm"
                    >
                      Edit
                    </button>
                    <button
                      onClick={() => handleDeleteGroup(group)}
                      disabled={deleteGroupMutation.isPending}
                      className="text-red-600 hover:text-red-800 text-sm disabled:opacity-50"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <p className="text-gray-400 mb-4">No display groups configured</p>
            <button onClick={handleCreateGroup} className="btn-primary">
              Create Your First Display Group
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
