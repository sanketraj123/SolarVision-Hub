<div align="center">

<img src="./docs/assets/hero-banner.svg" alt="SolarVision — Geospatial Rooftop Solar Intelligence" width="100%"/>

<br/><br/>

[![Live Demo](https://img.shields.io/badge/Live_Demo-solarvision--hub.vercel.app-f59e0b?style=for-the-badge&logo=vercel&logoColor=10213f)](https://solarvision-hub.vercel.app/)
![Python](https://img.shields.io/badge/Python-3.11+-10213f?style=for-the-badge&logo=python&logoColor=fbbf24)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Local_SQL-0f172a?style=for-the-badge&logo=sqlite&logoColor=38bdf8)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Vercel_Prod-1e3a8a?style=for-the-badge&logo=postgresql&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-Satellite_Map-15803d?style=for-the-badge&logo=leaflet&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-Serverless-000000?style=for-the-badge&logo=vercel&logoColor=white)

<br/>

**Search real locations · Inspect OpenStreetMap building footprints · Measure rooftops · Run NASA POWER solar feasibility · Export executive PDFs**

[Live Demo](https://solarvision-hub.vercel.app/) · [Architecture](#-system-architecture) · [Features](#-core-capabilities) · [Solar Model](#-solar-engineering-model) · [Database](#-sql-database-schema) · [API](#-api-endpoints) · [Deployment](#-live-deployment)

</div>

---

## ✨ Core Capabilities

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🛰️ Geospatial Search &amp; Footprints</h3>
      <ul>
        <li>Live location autocomplete via <b>OpenStreetMap Nominatim</b></li>
        <li>One-click <b>GPS location</b> &amp; quick city presets</li>
        <li>Configurable <b>Overpass footprint radius</b> (<code>500m</code> / <code>1000m</code> / <code>1500m</code>)</li>
        <li>Interactive <b>Leaflet.draw</b> polygon &amp; rectangle roof measurement</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>⚡ Transparent Solar Feasibility</h3>
      <ul>
        <li>Real irradiance via <b>NASA POWER</b> (<code>ALLSKY_SFC_SW_DWN</code>)</li>
        <li>Honest <code>4.2 kWh/m²/day</code> fallback when offline/unavailable</li>
        <li>Selectable panel specs (<code>450W</code> / <code>550W</code> / <code>600W</code>) &amp; tariff rates</li>
        <li>Instant <b>kWp</b>, yield, savings, payback &amp; <b>CO₂</b> calculations</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔐 SQL Auth &amp; Multi-Unit Workspace</h3>
      <ul>
        <li>Salted <code>PBKDF2-SHA256</code> hashing &amp; SQL session tokens</li>
        <li>Brute-force protection (5-attempt temporary lockout)</li>
        <li>Persistent units in Profile: <code>INR / USD / EUR / GBP</code>, <code>m² / ft²</code>, <code>kWh / MWh</code></li>
        <li>Live Dashboard KPIs, Project History &amp; Saved Reports</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>📄 Branded PDFs &amp; Jason Assistant</h3>
      <ul>
        <li>Client-side A4 PDF reports with KPI cards &amp; zebra tables</li>
        <li>Built-in <b>5-Year Cumulative Savings</b> chart inside PDFs</li>
        <li><b>Jason</b> context-aware SolarVision Assistant on Analyze page</li>
        <li>Supports optional <code>NUGEN_API_KEY</code> or built-in solar advisor</li>
      </ul>
    </td>
  </tr>
</table>

<div align="center">
  <br/>
  <img src="./docs/assets/metrics-showcase.svg" alt="SolarVision Live Feasibility Snapshot & 5-Year Savings Chart" width="100%"/>
</div>

---

## 🏗️ System Architecture

<div align="center">
  <img src="./docs/assets/architecture-flow.svg" alt="SolarVision System Architecture Pipeline" width="100%"/>
</div>

<details>
<summary><b>📁 View Complete Repository Layout</b></summary>

```text
SolarVision-AI/
├── api/
│   └── index.py                  # Vercel Python ASGI entrypoint
├── backend/
│   ├── main.py                   # FastAPI app, CORS, routers & static mount
│   ├── config.py                 # DB paths, external APIs & solar constants
│   ├── database/
│   │   ├── __init__.py
│   │   └── db.py                 # Dual SQLite / PostgreSQL connection layer
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py            # Pydantic request schemas
│   ├── routes/
│   │   ├── auth.py               # /api/auth/* & /api/profile
│   │   ├── analyze.py            # /api/location, /api/location/suggest, /api/buildings, /api/analyze
│   │   ├── projects.py           # /api/projects (summary + saved analyses)
│   │   ├── chat.py               # /api/chat (Jason assistant)
│   │   └── health.py             # /health (API + SQL connectivity)
│   └── services/
│       ├── auth_service.py       # PBKDF2 auth, 5-attempt lockout & session tokens
│       ├── location_service.py   # Nominatim geocoding & Overpass footprints
│       ├── solar_service.py      # NASA POWER climatology & feasibility formulas
│       ├── project_service.py    # Relational project CRUD & KPI aggregations
│       └── chat_service.py       # SolarVision Assistant engine
├── database/
│   ├── schema.sql                # SQLite relational DDL
│   └── schema_pg.sql             # PostgreSQL relational DDL
├── docs/assets/                  # Animated SVG diagrams & banners
├── frontend/
│   ├── index.html                # Landing page
│   ├── css/style.css             # UI design system
│   ├── js/
│   │   ├── api.js                # API client, auth session & unit formatters
│   │   ├── analyze.js            # Satellite map, footprint selection & calculation
│   │   └── nugen-chat.js         # SolarVision Assistant frontend controller
│   └── pages/
│       ├── login.html            # Split-screen Login & Registration
│       ├── dashboard.html        # Workspace KPIs & recent projects
│       ├── analyze.html          # Map workspace, calculator & Jason chat
│       ├── projects.html         # Saved rooftop analyses
│       ├── reports.html          # Feasibility reports & branded PDF export
│       └── profile.html          # Account details & unit preferences
├── requirements.txt              # Vercel Python dependencies
├── vercel.json                   # Static + Serverless routing config
└── .gitignore
```

</details>

---

## 🔬 Solar Engineering Model

> [!NOTE]
> Live geospatial & solar inputs are cleanly separated from screening assumptions. When NASA POWER or Overpass is unreachable, SolarVision surfaces an explicit fallback status and keeps manual drawing active.

| Parameter | Default / Formula | Configurable |
|---|---|---|
| **Usable Roof Area** | `Measured Roof Area × 0.80` | — |
| **Estimated Density** | `0.15 kWp / m²` of usable area | — |
| **Module Count & Size** | `floor((Estimated kWp × 1000) / Panel Wattage)` | `450 W` / `550 W` / `600 W` |
| **Annual Generation** | `System kWp × Daily Irradiance × 365 × 0.80 PR` | Live NASA POWER / `4.2` fallback |
| **Annual Savings** | `Annual kWh × Electricity Tariff` | `₹6` / `₹8` / `₹10` / `₹12` per kWh |
| **Installed Capex & Payback** | `System kWp × ₹55,000` → `Capex / Annual Savings` | Multi-currency view in Profile |
| **Annual CO₂ Avoided** | `Annual kWh × 0.82 kg CO₂/kWh` | — |

---

## 🗄️ SQL Database Schema

<details>
<summary><b>📊 View Relational Tables (SQLite &amp; PostgreSQL)</b></summary>

| Table | Purpose | Key Columns |
|---|---|---|
| **`users`** | User accounts, lockout state & unit preferences | `id`, `name`, `email` (unique), `password_hash`, `currency_unit`, `area_unit`, `energy_unit`, `failed_attempts`, `locked_until` |
| **`sessions`** | Authenticated Bearer tokens with expiration | `token` (PK), `user_id` (FK → `users.id`), `created_at`, `expires_at` |
| **`projects`** | Saved rooftop analyses & report snapshots | `id`, `user_id` (FK → `users.id`), `name`, `location`, `latitude`, `longitude`, `roof_area_m2`, `usable_area_m2`, `system_size_kwp`, `panel_count`, `annual_energy_kwh`, `annual_savings_inr`, `installation_cost_inr`, `payback_years`, `co2_avoided_kg`, `solar_status`, `live_solar`, `created_at` |

</details>

---

## 🔌 API Endpoints

<details>
<summary><b>📡 View Backend Endpoints (FastAPI)</b></summary>

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `GET` | `/health` | — | Verify API + SQL database connectivity |
| `POST` | `/api/auth/register` | — | Register account & issue session token |
| `POST` | `/api/auth/login` | — | Verify credentials & enforce 5-attempt lockout |
| `POST` | `/api/auth/logout` | `Bearer` | Revoke active session from `sessions` |
| `GET` / `PUT` | `/api/profile` | `Bearer` | Read or update display name & unit preferences |
| `POST` | `/api/location` | — | Geocode place query via Nominatim |
| `GET` | `/api/location/suggest` | — | Return up to 5 location suggestions (`?q=`) |
| `GET` | `/api/buildings` | — | Load Overpass building footprints (`?lat=&lon=&radius=`) |
| `POST` | `/api/analyze` | — | Compute solar feasibility with NASA POWER data |
| `GET` / `POST` | `/api/projects` | `Bearer` | List saved projects + summary KPIs, or save a project |
| `POST` | `/api/chat` | — | Context-aware SolarVision Assistant (`Jason`) |

</details>

---

## 🌐 Live Deployment

<div align="center">

| Service | Live URL |
|---|---|
| **SolarVision Web App** | **[https://solarvision-hub.vercel.app/](https://solarvision-hub.vercel.app/)** |
| **API Health Check** | **[https://solarvision-hub.vercel.app/health](https://solarvision-hub.vercel.app/health)** |

</div>

### Vercel Configuration
- **Static Frontend:** Served from `frontend/` via `vercel.json` (`outputDirectory: "frontend"`).
- **FastAPI Serverless Backend:** Mounted at `/api/*` and `/health` via `api/index.py`.
- **Environment Variables (Project Settings):**
  - `DATABASE_URL` — PostgreSQL connection string (Neon / Supabase / Vercel Postgres) for persistent cloud SQL storage
  - `NUGEN_API_KEY` — optional LLM inference key for the assistant (built-in contextual responses work without it)

<br/>

<div align="center">
  <img src="./docs/assets/footer-wave.svg" alt="SolarVision Footer" width="100%"/>
</div>
