# Service Roster Display Board

A modern, feature-rich application for displaying church service team rosters with live photos from Planning Center Online and Google Drive. Built specifically for dual-display TV setups with automatic schedule management and volunteer statistics.

## ✨ Features

### Core Functionality
- 🎯 **Service Type Management** - Track multiple service types (Sunday AM, PM, Wednesday, etc.)
- 👥 **Team & Position Configuration** - Select which teams and positions to display
- 📅 **Automatic Schedule Sync** - Pull schedules from Planning Center Online
- 📸 **Photo Integration** - Automatic photo matching from Google Drive with caching
- 📺 **TV Display Mode** - Full-screen presentation mode optimized for TVs
- 🔄 **Real-time Updates** - Auto-refresh every 30 seconds

### Advanced Features
- 📊 **Volunteer Statistics** - Track acceptance rates and assignment history
  - Color-coded acceptance rate badges (Green ≥80%, Yellow 50-79%, Red <50%)
  - Position-specific "reps" counter showing times scheduled for each role
  - Historical data tracking (2 years or full service type history)
- 🎭 **Multiple People Per Position** - Stack multiple volunteers vertically for shared positions
- ⏰ **Automatic Schedule Activation** - Schedules go live based on configurable lead time
  - Automatic override of manual settings when scheduled time arrives
  - Auto-completion when service time ends
- 🖥️ **Dual Display Support** - URL-based group persistence for multi-screen setups
- ✏️ **Manual Overrides** - Last-minute name changes without touching PCO
- 📋 **Display Groups** - Organize positions into customizable groups (grid, list, or column layouts)

## 🏗️ Architecture

- **Backend**: FastAPI (Python 3.11+) with SQLite database
- **Frontend**: React 18+ with TypeScript, Vite, and Tailwind CSS
- **Deployment**: Docker Compose for production, or standalone for development
- **Integrations**: Planning Center Online API, Google Drive API (optional)

## 🚀 Quick Start

### Prerequisites

- **For Docker deployment**: Docker and Docker Compose
- **For development**: Python 3.11+, Node.js 18+
- Planning Center Online account with API access
- (Optional) Google Drive account for photos

### Installation

1. **Clone or download this repository**

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```

3. **Edit `.env` with your credentials**
   ```bash
   # Required
   PCO_CLIENT_ID=your_pco_client_id
   PCO_CLIENT_SECRET=your_pco_client_secret

   # Optional (for photos)
   GDRIVE_CLIENT_ID=your_gdrive_client_id
   GDRIVE_CLIENT_SECRET=your_gdrive_client_secret
   GDRIVE_FOLDER_ID=your_folder_id
   ```

4. **For Google Drive integration (optional)**
   - Create a service account in Google Cloud Console
   - Download the JSON key file
   - Rename it to `service-account.json` and place in project root

5. **Start the application**

   **Option A: Using Docker (Recommended for Production)**
   ```bash
   chmod +x start.sh
   ./start.sh
   ```

   **Option B: Development Mode (No Docker Required)**
   ```bash
   chmod +x start-dev.sh
   ./start-dev.sh
   ```

6. **Access the application**
   - **With Docker**: http://localhost:9059
   - **Development Mode**: http://localhost:3000
   - **API Docs**: http://localhost:8000/api/docs

## 🔑 Getting API Credentials

### Planning Center Online

1. Go to https://api.planningcenteronline.com/oauth/applications
2. Create a new "Personal Access Token"
3. Note your Client ID and Client Secret
4. Add them to your `.env` file

### Google Drive (Optional - for photos)

1. Go to https://console.cloud.google.com
2. Create a new project
3. Enable Google Drive API
4. Create a Service Account
5. Download the JSON key file as `service-account.json`
6. Share your photos folder with the service account email
7. Add the folder ID to `.env` as `GDRIVE_FOLDER_ID`

## 📖 Usage Guide

### Initial Setup

1. **Add Service Types**
   - Go to Configuration → Service Types
   - Click "Add Service Type"
   - Enter the PCO Service Type ID (found in PCO URL)
   - Set lead time (hours before service to go live, e.g., 2 hours)

2. **Configure Teams & Positions**
   - Click "Configure" on a service type
   - Select which teams and positions to display
   - Positions will auto-sync from PCO

3. **Create Display Groups**
   - Go to Configuration → Display Groups
   - Create groups like "AM Production", "All Day Production", etc.
   - Choose layout: grid (cards), list (rows), or columns (vertical)
   - Assign positions to groups in the position configuration

4. **Sync Schedules**
   - Go to Schedules → Click "Refresh from PCO"
   - Schedules automatically pull from Planning Center
   - Photos auto-match if Google Drive is configured

5. **View Statistics** (optional)
   - Sync historical data: `POST /api/statistics/sync-historical?lookback_days=730`
   - Recalculate stats: `POST /api/statistics/recalculate`
   - Statistics show acceptance rates and position-specific rep counts

### TV Display Mode

1. **Single Display**
   - Click "Open TV Display" or go to `/display`
   - Select display groups using checkboxes
   - Press `F` for fullscreen
   - Press `ESC` to exit fullscreen

2. **Dual Display Setup**
   - **Display 1**: Open `/display`, select "AM Production", press `F`
   - **Display 2**: Open `/display` in new window, select "All Day Production", press `F`
   - Each browser window remembers its group selection via URL
   - Bookmark each URL for easy setup

3. **Reordering Positions**
   - Use drag handles (⋮⋮) in preview mode to reorder
   - Or use arrow buttons to move positions
   - Order is preserved in fullscreen mode

### Schedule Management

- **Automatic Activation**:
  - Schedules automatically go live based on lead time
  - Override any manual settings when scheduled time arrives
  - Auto-deactivate 3 hours after service time

- **Manual Control**:
  - Click "Activate" to manually make a schedule live
  - Click "Deactivate" to turn off current live schedule
  - Manual activations are overridden by automatic scheduling

- **Name Overrides**:
  - Click on any person's name in assignments
  - Enter override name (displayed instead of PCO name)
  - Useful for last-minute substitutions

## 📊 Statistics & Badges

The system tracks and displays volunteer statistics:

### Acceptance Rate Badge
- **Calculation**: (confirmed / (confirmed + declined)) × 100%
- **Colors**:
  - 🟢 Green: ≥80% acceptance rate
  - 🟡 Yellow: 50-79% acceptance rate
  - 🔴 Red: <50% acceptance rate
  - ⚪ Gray: "New volunteer" (no response history)

### Reps Counter
- Shows times scheduled for that **specific position**
- Example: "5 reps" = scheduled 5 times as Worship Leader
- Counts all assignments (confirmed + declined + pending)

### API Endpoints
- `POST /api/statistics/sync-historical` - Backfill historical data
- `POST /api/statistics/recalculate` - Recalculate all statistics
- `GET /api/statistics/people/{pco_person_id}` - Get person's stats
- `POST /api/schedules/auto-activate` - Manually trigger schedule activation

## 🛠️ Development

### Backend Development

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

The frontend will proxy API requests to http://localhost:8000

### Running Tests

```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
```

## 📁 Project Structure

```
PCODisplayBoard/
├── backend/
│   ├── app/
│   │   ├── api/              # API endpoint routers
│   │   │   ├── display.py    # TV display data endpoint
│   │   │   ├── schedules.py  # Schedule management
│   │   │   ├── statistics.py # Statistics tracking
│   │   │   └── ...
│   │   ├── core/             # Config and database
│   │   ├── models/           # SQLAlchemy models & Pydantic schemas
│   │   └── services/         # Business logic (PCO, GDrive, Stats)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable React components
│   │   ├── pages/            # Page components
│   │   │   └── DisplayPage.tsx  # Main TV display with dual-screen support
│   │   ├── lib/              # API client
│   │   └── types/            # TypeScript interfaces
│   ├── Dockerfile
│   ├── nginx.conf            # Production nginx config
│   └── package.json
├── data/                     # SQLite DB and cached photos (git-ignored)
├── docker-compose.yml        # Production deployment
├── .env                      # Your credentials (git-ignored)
├── .env.example              # Template for credentials
├── .gitignore                # Excludes secrets and build artifacts
└── README.md                 # This file
```

## 🐳 Docker Commands

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# View backend logs only
docker-compose logs -f backend

# Stop services
docker-compose stop

# Stop and remove containers
docker-compose down

# Rebuild after code changes
docker-compose up -d --build

# View running containers
docker-compose ps

# Access backend shell
docker-compose exec backend bash
```

## 🔧 API Endpoints

Full API documentation: http://localhost:8000/api/docs

### Key Endpoints

**Health & System**
- `GET /api/health` - System health check

**Service Types**
- `GET /api/service-types` - List all service types
- `POST /api/service-types` - Create new service type
- `GET /api/service-types/{id}/teams` - Get teams for service type

**Schedules**
- `GET /api/schedules` - List all schedules
- `GET /api/schedules/current` - Get currently live schedule
- `POST /api/schedules/refresh` - Sync from PCO
- `POST /api/schedules/{id}/activate` - Manually activate
- `POST /api/schedules/auto-activate` - Trigger automatic activation

**Display**
- `GET /api/display/current` - Get formatted display data (for TV)

**Statistics**
- `POST /api/statistics/sync-historical` - Backfill historical assignment data
- `POST /api/statistics/recalculate` - Recalculate all statistics
- `GET /api/statistics/people/{pco_person_id}` - Get person statistics

**Photos**
- `POST /api/photos-api/sync` - Sync photos from Google Drive
- `GET /api/photos/{filename}` - Serve cached photo

## ❓ Troubleshooting

### Backend won't start
- Check logs: `docker-compose logs backend`
- Verify `.env` file exists with valid credentials
- Ensure port 8000 is not in use: `lsof -i :8000`
- Check database permissions in `data/` directory

### Frontend won't connect to backend
- Verify backend is running: `docker-compose ps`
- Test API directly: `curl http://localhost:8000/api/health`
- Check CORS settings in `.env` (`ALLOWED_ORIGINS`)
- Review nginx logs: `docker-compose logs frontend`

### Photos not loading
- Verify Google Drive credentials in `.env`
- Check service account JSON file exists: `ls -la service-account.json`
- Verify folder is shared with service account email
- Check photo cache: `ls -la data/photos`
- Sync manually: `POST /api/photos-api/sync`

### Schedule sync issues
- Verify PCO credentials are correct
- Check PCO service type ID matches PCO
- Review sync errors in logs
- Test PCO API access: Check API docs response

### Statistics not showing
- Run historical sync: `POST /api/statistics/sync-historical?lookback_days=730`
- Recalculate: `POST /api/statistics/recalculate`
- Verify `person_statistics` table exists in database

### Display not updating automatically
- Check schedule refresh runs: Manually trigger `POST /api/schedules/refresh`
- Verify auto-activation: `POST /api/schedules/auto-activate`
- Check lead time settings on service type
- Review schedule status in admin UI

## 🚢 Deploying to GitHub

Before pushing to GitHub, ensure secrets are protected:

```bash
# Initialize git repository (if not already done)
git init

# Verify .gitignore is working
git status

# Should NOT show:
# - .env
# - service-account.json
# - data/
# - *.db files

# Stage and commit
git add .
git commit -m "Initial commit"

# Add remote and push
git remote add origin https://github.com/yourusername/your-repo.git
git branch -M main
git push -u origin main
```

**Important**: The `.gitignore` file already excludes:
- `.env` (your credentials)
- `service-account.json` (Google Drive keys)
- `data/` directory (database and cached photos)
- `.claude/` (AI assistant settings)

## 📝 License

MIT License - Feel free to use and modify for your organization.

## 🙏 Credits

Built as a modern replacement for legacy roster display systems, specifically designed for church service teams using Planning Center Online.

## 🗺️ Roadmap

- ✅ Phase 1: Core backend and frontend architecture
- ✅ Phase 2: Planning Center Online integration
- ✅ Phase 3: Configuration UI for service types and positions
- ✅ Phase 4: Google Drive photo integration
- ✅ Phase 5: Schedule management and auto-activation
- ✅ Phase 6: TV display mode with fullscreen and dual-display support
- ✅ Phase 7: Statistics tracking and acceptance rate badges
- 🔄 Phase 8: Performance optimizations and polish
- 📋 Future: Additional reporting features, mobile app, notifications

## 💬 Support

For questions or issues:
1. Check the API documentation: http://localhost:8000/api/docs
2. Review logs: `docker-compose logs -f`
3. Check this README and design documents
4. Open an issue on GitHub (if public repository)

---

Made with ❤️ for church tech teams
