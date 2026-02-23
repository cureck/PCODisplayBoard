import { useQuery } from '@tanstack/react-query';
import { getCurrentDisplay } from '../lib/api';
import { useEffect, useState } from 'react';
import { format } from 'date-fns';
import { useSearchParams } from 'react-router-dom';

export default function DisplayPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [selectedGroupIds, setSelectedGroupIds] = useState<string[]>([]);
  const [customOrder, setCustomOrder] = useState<string[]>([]); // Array of position IDs in custom order

  const { data: display } = useQuery({
    queryKey: ['current-display'],
    queryFn: async () => (await getCurrentDisplay()).data,
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  // Initialize selected groups from URL parameter or auto-select first group
  useEffect(() => {
    if (display?.groups && display.groups.length > 0 && selectedGroupIds.length === 0) {
      // Check if there are group IDs in the URL
      const urlGroups = searchParams.get('groups');

      if (urlGroups) {
        // Use groups from URL
        const groupIds = urlGroups.split(',').filter(id =>
          display.groups.some(g => g.id === id)
        );
        if (groupIds.length > 0) {
          setSelectedGroupIds(groupIds);
          return;
        }
      }

      // No URL params or invalid IDs, auto-select first group
      setSelectedGroupIds([display.groups[0].id]);
    }
  }, [display, selectedGroupIds, searchParams]);

  // Reset custom order when selected groups change
  useEffect(() => {
    if (display?.groups) {
      const selectedGroups = display.groups.filter((g) => selectedGroupIds.includes(g.id));
      const allPositions = selectedGroups.flatMap((group) =>
        group.positions.filter((position) => position.assignments.length > 0)
      );
      setCustomOrder(allPositions.map(p => p.id));
    }
  }, [selectedGroupIds, display]);

  // Update URL when selected groups change
  useEffect(() => {
    if (selectedGroupIds.length > 0) {
      setSearchParams({ groups: selectedGroupIds.join(',') });
    }
  }, [selectedGroupIds, setSearchParams]);

  useEffect(() => {
    const handleKeyPress = (e: KeyboardEvent) => {
      if (e.key === 'f' || e.key === 'F') {
        toggleFullscreen();
      } else if (e.key === 'Escape' && isFullscreen) {
        exitFullscreen();
      }
    };

    document.addEventListener('keydown', handleKeyPress);
    return () => document.removeEventListener('keydown', handleKeyPress);
  }, [isFullscreen]);

  const toggleFullscreen = () => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen();
      setIsFullscreen(true);
    } else {
      document.exitFullscreen();
      setIsFullscreen(false);
    }
  };

  const exitFullscreen = () => {
    if (document.fullscreenElement) {
      document.exitFullscreen();
      setIsFullscreen(false);
    }
  };

  if (!display?.schedule) {
    return (
      <div className="flex items-center justify-center h-screen bg-gradient-to-br from-primary-900 to-primary-700">
        <div className="text-center text-white">
          <h1 className="text-4xl font-bold mb-4">No Active Schedule</h1>
          <p className="text-xl">Waiting for service to begin...</p>
        </div>
      </div>
    );
  }

  const selectedGroups = display.groups.filter((g) => selectedGroupIds.includes(g.id));

  // Get all positions from selected groups
  const allSelectedPositions = selectedGroups.flatMap((group) =>
    group.positions.filter((position) => position.assignments.length > 0)
  );

  // Sort positions by custom order
  const orderedPositions = customOrder
    .map(id => allSelectedPositions.find(p => p.id === id))
    .filter(Boolean) as typeof allSelectedPositions;

  // Helper functions for reordering
  const movePosition = (fromIndex: number, toIndex: number) => {
    const newOrder = [...customOrder];
    const [movedId] = newOrder.splice(fromIndex, 1);
    newOrder.splice(toIndex, 0, movedId);
    setCustomOrder(newOrder);
  };

  // Helper function to get acceptance rate badge color
  const getAcceptanceRateColor = (rate: number | null | undefined): string => {
    if (rate === null || rate === undefined) return 'bg-gray-500/80';
    if (rate >= 80) return 'bg-green-500/80';
    if (rate >= 50) return 'bg-yellow-500/80';
    return 'bg-red-500/80';
  };

  // Fullscreen TV Mode - Show positions from all selected groups in custom order
  if (isFullscreen && orderedPositions.length > 0) {
    return (
      <div className="fixed inset-0 w-screen h-screen bg-black flex gap-2 p-2 overflow-hidden">
        {orderedPositions.map((position) => (
            <div
              key={position.id}
              className="flex-1 flex flex-col gap-2 min-w-0"
              style={{ containerType: 'size' }}
            >
              {/* Position Name at Very Top */}
              <div className="bg-gray-800/90 rounded-lg px-4 py-3 text-center flex-shrink-0">
                <div
                  className="font-bold text-white drop-shadow-lg leading-tight"
                  style={{
                    fontSize: 'min(2rem, 6cqw)',
                    overflowWrap: 'break-word',
                    hyphens: 'auto'
                  }}
                >
                  {position.name}
                </div>
              </div>

              {/* Stacked people sections - each with their own photo background */}
              {position.assignments.map((assignment, idx) => (
                <div
                  key={idx}
                  className="flex-1 relative rounded-lg overflow-hidden"
                  style={{ minHeight: '200px' }}
                >
                  {/* Background Image or Gradient for this person */}
                  {assignment.photo_url ? (
                    <>
                      <img
                        src={assignment.photo_url}
                        alt={assignment.person_name}
                        className="absolute inset-0 w-full h-full object-cover"
                      />
                      {/* Dark overlay for better text readability */}
                      <div className="absolute inset-0 bg-black/40" />
                    </>
                  ) : (
                    <div className="absolute inset-0 bg-gradient-to-br from-gray-700 via-gray-600 to-gray-800" />
                  )}

                  {/* Person Content - name and badges at bottom */}
                  <div className="relative h-full flex flex-col justify-between p-4 md:p-6 text-white">
                    {/* Empty space at top to show photo */}
                    <div className="flex-1 min-h-0" />

                    {/* Person Name and Stats at Bottom */}
                    <div className="text-center px-2 max-w-full">
                      <div
                        className="font-bold drop-shadow-2xl leading-tight inline-block max-w-full mb-3"
                        style={{
                          fontSize: position.assignments.length === 1 ? 'min(4rem, 12cqw)' : 'min(2.5rem, 8cqw)',
                          overflowWrap: 'break-word',
                          hyphens: 'auto'
                        }}
                      >
                        {assignment.person_name}
                      </div>

                      {/* Statistics Badges */}
                      <div className="flex gap-2 justify-center flex-wrap">
                        {assignment.acceptance_rate !== null && assignment.acceptance_rate !== undefined ? (
                          <span className={`${getAcceptanceRateColor(assignment.acceptance_rate)} px-3 py-1.5 rounded-full font-semibold drop-shadow-lg`}
                            style={{ fontSize: position.assignments.length === 1 ? 'min(1.5rem, 5cqw)' : 'min(1rem, 3.5cqw)' }}>
                            {Math.round(assignment.acceptance_rate)}% accept
                          </span>
                        ) : (
                          <span className="bg-gray-500/80 px-3 py-1.5 rounded-full font-semibold drop-shadow-lg"
                            style={{ fontSize: position.assignments.length === 1 ? 'min(1.5rem, 5cqw)' : 'min(1rem, 3.5cqw)' }}>
                            New volunteer
                          </span>
                        )}
                        {assignment.times_scheduled !== null && assignment.times_scheduled !== undefined && (
                          <span className="bg-blue-500/80 px-3 py-1.5 rounded-full font-semibold drop-shadow-lg"
                            style={{ fontSize: position.assignments.length === 1 ? 'min(1.5rem, 5cqw)' : 'min(1rem, 3.5cqw)' }}>
                            {assignment.times_scheduled} reps
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ))}
      </div>
    );
  }

  // Normal Mode - Show group selector and preview
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 to-gray-800 text-white p-8">
      {/* Header */}
      <div className="text-center mb-8">
        <h1 className="text-5xl font-bold mb-2">{display.schedule.service_type_name}</h1>
        <p className="text-2xl text-gray-300">
          {format(new Date(display.schedule.service_date), 'MMMM d, yyyy • h:mm a')}
        </p>
        <p className="text-xl text-gray-400 mt-2">{display.schedule.title}</p>
      </div>

      {/* Group Selector */}
      <div className="max-w-4xl mx-auto mb-8">
        <label className="block text-lg font-semibold mb-3 text-center">
          Select Groups for TV Display (click to toggle)
        </label>
        <div className="flex gap-3 justify-center flex-wrap">
          {display.groups.map((group) => {
            const isSelected = selectedGroupIds.includes(group.id);
            return (
              <button
                key={group.id}
                onClick={() => {
                  if (isSelected) {
                    // Deselect if already selected (but keep at least one selected)
                    if (selectedGroupIds.length > 1) {
                      setSelectedGroupIds(selectedGroupIds.filter(id => id !== group.id));
                    }
                  } else {
                    // Add to selection
                    setSelectedGroupIds([...selectedGroupIds, group.id]);
                  }
                }}
                className={`px-6 py-3 rounded-lg font-semibold transition-all relative ${
                  isSelected
                    ? 'bg-primary-600 text-white shadow-lg scale-105'
                    : 'bg-white/10 hover:bg-white/20 text-gray-300'
                }`}
              >
                {isSelected && (
                  <span className="absolute top-1 right-1 text-white text-xs">✓</span>
                )}
                {group.name}
              </button>
            );
          })}
        </div>
        {selectedGroupIds.length > 1 && (
          <p className="text-center text-sm text-gray-400 mt-2">
            {selectedGroupIds.length} groups selected
          </p>
        )}
      </div>

      {/* Position Order Control */}
      {orderedPositions.length > 0 && (
        <div className="max-w-6xl mx-auto mb-8">
          <h3 className="text-xl font-semibold mb-4 text-center">
            Display Order (drag or use arrows to reorder)
          </h3>
          <div className="bg-gray-800 rounded-lg p-4">
            <div className="flex flex-wrap gap-2">
              {orderedPositions.map((position, index) => (
                <div
                  key={position.id}
                  className="flex items-center gap-2 bg-gray-700 rounded-lg px-4 py-3 group"
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.effectAllowed = 'move';
                    e.dataTransfer.setData('text/plain', index.toString());
                  }}
                  onDragOver={(e) => {
                    e.preventDefault();
                    e.dataTransfer.dropEffect = 'move';
                  }}
                  onDrop={(e) => {
                    e.preventDefault();
                    const fromIndex = parseInt(e.dataTransfer.getData('text/plain'));
                    movePosition(fromIndex, index);
                  }}
                >
                  {/* Drag Handle */}
                  <span className="cursor-move text-gray-400 hover:text-gray-200">
                    ⋮⋮
                  </span>

                  {/* Position Info */}
                  <div className="flex-1 min-w-0">
                    <div className="font-semibold text-white truncate">
                      {position.assignments.length === 1
                        ? position.assignments[0].person_name
                        : `${position.assignments.map(a => a.person_name).join(', ')}`
                      }
                    </div>
                    <div className="text-sm text-gray-400 truncate">
                      {position.name} {position.assignments.length > 1 && `(${position.assignments.length} people)`}
                    </div>
                  </div>

                  {/* Arrow Buttons */}
                  <div className="flex gap-1">
                    <button
                      onClick={() => movePosition(index, Math.max(0, index - 1))}
                      disabled={index === 0}
                      className="p-1 rounded hover:bg-gray-600 disabled:opacity-30 disabled:cursor-not-allowed"
                      title="Move left"
                    >
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                      </svg>
                    </button>
                    <button
                      onClick={() => movePosition(index, Math.min(orderedPositions.length - 1, index + 1))}
                      disabled={index === orderedPositions.length - 1}
                      className="p-1 rounded hover:bg-gray-600 disabled:opacity-30 disabled:cursor-not-allowed"
                      title="Move right"
                    >
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                      </svg>
                    </button>
                  </div>
                </div>
              ))}
            </div>
            <p className="text-sm text-gray-400 mt-3 text-center">
              Drag cards or use ← → arrows to change the order they appear in fullscreen
            </p>
          </div>
        </div>
      )}

      {/* Preview of Selected Groups */}
      {selectedGroups.length > 0 && (
        <div className="max-w-7xl mx-auto space-y-8">
          {selectedGroups.map((group) => (
            <div key={group.id}>
              <h2 className="text-3xl font-bold mb-6 text-center text-primary-300">
                {group.name}
              </h2>

              <div className="grid gap-6 grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
                {group.positions
                  .filter((position) => position.assignments.length > 0)
                  .map((position) => (
                    <div
                      key={position.id}
                      className="bg-white/10 backdrop-blur-sm rounded-lg p-6 text-center"
                    >
                      <p className="text-lg text-gray-300 mb-3 font-semibold">{position.name}</p>

                      {/* Stack multiple people */}
                      <div className="space-y-4">
                        {position.assignments.map((assignment, idx) => (
                          <div key={idx} className="border-t border-white/20 pt-4 first:border-t-0 first:pt-0">
                            {assignment.photo_url && (
                              <div className="mb-3 flex justify-center">
                                <img
                                  src={assignment.photo_url}
                                  alt={assignment.person_name}
                                  className="w-24 h-24 rounded-full object-cover border-4 border-primary-400"
                                />
                              </div>
                            )}
                            <h3 className="text-xl font-bold mb-2">
                              {assignment.person_name}
                            </h3>

                            {/* Statistics Badges */}
                            <div className="flex gap-2 justify-center flex-wrap text-xs">
                              {assignment.acceptance_rate !== null && assignment.acceptance_rate !== undefined ? (
                                <span className={`${getAcceptanceRateColor(assignment.acceptance_rate)} px-3 py-1 rounded-full font-semibold`}>
                                  {Math.round(assignment.acceptance_rate)}%
                                </span>
                              ) : (
                                <span className="bg-gray-600 px-3 py-1 rounded-full font-semibold">
                                  New
                                </span>
                              )}
                              {assignment.times_scheduled !== null && assignment.times_scheduled !== undefined && (
                                <span className="bg-blue-600 px-3 py-1 rounded-full font-semibold">
                                  {assignment.times_scheduled} reps
                                </span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Footer Instructions */}
      <div className="fixed bottom-4 left-0 right-0 text-center text-sm text-gray-400">
        <p>Press [F] for fullscreen TV mode | Press [ESC] to exit</p>
      </div>
    </div>
  );
}
