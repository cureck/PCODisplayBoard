import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import HomePage from './pages/HomePage';
import ConfigPage from './pages/ConfigPage';
import SchedulesPage from './pages/SchedulesPage';
import DisplayPage from './pages/DisplayPage';

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-900">
        <nav className="bg-gray-800 shadow-lg border-b border-gray-700">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between h-16">
              <div className="flex space-x-8">
                <Link
                  to="/"
                  className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-100 border-b-2 border-primary-500"
                >
                  Service Roster Display
                </Link>
                <Link
                  to="/config"
                  className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-400 hover:text-gray-100 hover:border-b-2 hover:border-gray-500"
                >
                  Configuration
                </Link>
                <Link
                  to="/schedules"
                  className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-400 hover:text-gray-100 hover:border-b-2 hover:border-gray-500"
                >
                  Schedules
                </Link>
                <Link
                  to="/display"
                  className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-400 hover:text-gray-100 hover:border-b-2 hover:border-gray-500"
                  target="_blank"
                >
                  TV Display
                </Link>
              </div>
            </div>
          </div>
        </nav>

        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/config" element={<ConfigPage />} />
            <Route path="/schedules" element={<SchedulesPage />} />
            <Route path="/display" element={<DisplayPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
