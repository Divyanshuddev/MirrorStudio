# Virtual Mirror Studio – 100+ Frames

**Live App (Vercel):** https://mirror-studio-ruddy.vercel.app/  
**Backend API (Render):** https://mirrorstudio.onrender.com/api/health

A modern, privacy-first virtual smart mirror and digital photo booth web application built with **Next.js (App Router)**, **React**, **TypeScript**, **Tailwind CSS**, **HTML Canvas API**, and an optional **Python FastAPI + Pillow** backend.

Users can open the site immediately—with **no login, no signup, and no database**—start their camera, try **100 unique decorative mirror frames** across 10 curated categories, edit brightness/contrast/zoom/orientation, and download high-resolution PNG or JPEG portraits with the selected frame composited into the final image.

---

## Key Features

- **Real Device Camera Access**: Uses `navigator.mediaDevices.getUserMedia()` with front-facing camera preference on mobile, multi-camera switching, live mirror flip toggle, graceful permission-denied/no-camera handling, and full track cleanup on stop/exit.
- **153 Unique Mirror Frames (15 Categories)**:
  1. Social Media (`social`) — 12 frames
  2. Classic Wooden (`classic`) — 10 frames
  3. Luxury Gold (`luxury`) — 10 frames
  4. Minimal Modern (`modern`) — 10 frames
  5. Floral (`floral`) — 10 frames
  6. Vintage (`vintage`) — 10 frames
  7. Royal Ornamental (`royal`) — 10 frames
  8. Neon (`neon`) — 10 frames
  9. Cute & Pastel (`pastel`) — 10 frames
  10. Festive (`festive`) — 10 frames
  11. Creative Artistic (`artistic`) — 10 frames
  12. Anime (`anime`) — 11 frames
  13. Cartoon (`cartoon`) — 10 frames
  14. TV Shows (`tvshows`) — 10 frames
  15. Marvel & Hero (`marvel`) — 10 frames
- **Interactive Frame Gallery**: Instant search, category filters, local browser favorites (`localStorage`), lazy-loaded mirror-sheen thumbnails, desktop multi-column grid, and mobile horizontal scroll strip.
- **Client-Side Canvas Composition & Photo Editor**: 3s/5s/instant countdown, shutter flash animation, brightness/contrast/zoom/mirror adjustments, retake, session photo strip, and high-res **1600×1200 PNG & JPEG** downloads processed 100% locally in the browser.
- **Optional FastAPI + Pillow Backend**: Serves frame metadata (`/api/frames`, `/api/frames/categories`, `/api/frames/{frame_id}`), health check (`/api/health`), and optional stateless in-memory image composition (`POST /api/process-image`) with zero disk persistence.

---

## Project Structure

```text
.
├── backend/
│   ├── main.py
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── requirements.txt
│   ├── data/
│   │   └── frames.json
│   ├── routes/
│   │   ├── frames.py
│   │   └── image_processing.py
│   └── services/
│       └── image_service.py
├── frontend/
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   ├── globals.css
│   │   └── components/
│   │       ├── AboutModal.tsx
│   │       ├── CameraControls.tsx
│   │       ├── CameraPreview.tsx
│   │       ├── FrameCard.tsx
│   │       ├── FrameGallery.tsx
│   │       ├── Header.tsx
│   │       ├── PhotoEditor.tsx
│   │       └── PhotoPreview.tsx
│   ├── lib/
│   │   ├── camera.ts
│   │   ├── canvas.ts
│   │   ├── frames.ts
│   │   └── frames-data.json
│   ├── public/frames/<category>/
│   ├── types/index.ts
│   ├── .env.example
│   └── package.json
├── scripts/
│   └── generate_frames.py
└── README.md
```

---

## Setup & Running Locally (No Docker)

### 1. Backend (FastAPI with `uv`)

```bash
cd backend
uv sync
uv run uvicorn main:app --reload --port 8000
```

Or if activating the virtual environment directly:

```bash
cd backend
uv venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
uv sync
uvicorn main:app --reload --port 8000
```

Backend environment variables (optional):
- `CORS_ORIGINS` — Comma-separated allowed origins (default: `http://localhost:3000,http://127.0.0.1:3000`)
- `CORS_ORIGIN_REGEX` — Regex for preview/production origins (default: `https://.*\.vercel\.app`)
- `FRAMES_PUBLIC_DIR` — Path to `frontend/public` where SVG frame assets reside (auto-detected by default)
- `FRONTEND_PUBLIC_URL` — Optional fallback URL (e.g. your Vercel site URL) if `backend/` is deployed standalone without `frontend/public`

### 2. Frontend (Next.js)

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Frontend environment variables (`frontend/.env.local`):
- `NEXT_PUBLIC_API_URL` — Base URL of the FastAPI server (default: `http://localhost:8000`)

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Deploying to Render (Backend) & Vercel (Frontend)

### 1. Deploy Backend to Render
A `render.yaml` Blueprint is included at the repository root. You can either connect the repo as a **Render Blueprint** or create a **Web Service** manually with:
- **Root Directory**: `backend`
- **Runtime**: `Python 3`
- **Build Command**: `pip install uv && uv sync --frozen`
- **Start Command**: `uv run uvicorn main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/api/health`
- **Environment Variables**:
  - `PYTHON_VERSION` = `3.12.8`
  - `CORS_ORIGINS` = `https://your-custom-domain.com` (optional)
  - `CORS_ORIGIN_REGEX` = `https://.*\.vercel\.app` (allows Vercel production & preview URLs)

### 2. Deploy Frontend to Vercel
Import the repository into **Vercel** (`frontend/vercel.json` is included):
- **Root Directory**: `frontend`
- **Framework Preset**: `Next.js`
- **Install Command**: `npm install`
- **Build Command**: `npm run build`
- **Environment Variables**:
  - `NEXT_PUBLIC_API_URL` = `https://<your-render-service>.onrender.com`

> Note: Camera access (`getUserMedia`) works automatically on Vercel because Vercel serves over **HTTPS**.

---

## Privacy Architecture

- **No Authentication**: No accounts, passwords, emails, or personal information are collected.
- **No Remote Photo Storage**: Camera feeds and captured portraits remain strictly in browser memory by default.
- **Local Preferences Only**: Only frame favorite IDs and countdown preferences are stored in `localStorage`.
- **Stateless Optional API**: `POST /api/process-image` processes images in memory (`BytesIO`) and returns the result immediately without writing user images to disk.
