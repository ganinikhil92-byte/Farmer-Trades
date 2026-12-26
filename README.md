# Farmer Trades — Direct Farmer-to-Buyer Marketplace & Agri-Services

**Farmer Trades** is a full-stack agricultural marketplace and smart farming platform connecting farmers and wholesale buyers directly across Karnataka, featuring live APMC market insights, ML-powered crop & yield predictions, soil testing workflows, Razorpay checkout, and a separate MFA-protected Administration Portal.

## Architecture

- **`backend/`** — Python **FastAPI** + **SQLAlchemy** (SQLite + optional Cloud Firestore sync), Razorpay payment verification, ML prediction services, and RBAC/TOTP MFA admin APIs.
- **`frontend/`** — **React 19 + TypeScript + Vite 8 + Tailwind CSS v4** public marketplace, Farmer Portal, and Buyer Portal (`farmers-trades` hosting target).
- **`admin-frontend/`** — Isolated **React 19 + TypeScript + Vite 8** Administration Portal (`farmers-trades-admin` hosting target, `noindex, nofollow`).

## Key Features

- **Direct Produce Marketplace:** Browse cereals, millets, pulses, oilseeds, spices, vegetables, and fruits with search, sorting, and seller-uploaded produce imagery.
- **Farmer Portal:** Manage crop listings, track selling history, subscribe to trading passes, book & track ₹1,000 soil tests, view weather forecasts & nearest APMCs, and run ML crop, yield, and fertilizer predictions.
- **Buyer Portal & Atomic Cart Checkout:** Single-item and multi-item cart checkout (`POST /api/orders/batch`) backed by server-side pricing, atomic inventory updates, and Razorpay HMAC signature + amount verification.
- **Hardened Admin Portal:** Separate subdomain SPA with mandatory Google Authenticator-compatible TOTP MFA (`pyotp`, AES-256-GCM encrypted secrets at rest, hashed single-use recovery codes), role-based access control (`super_admin`, `admin`, `marketplace_manager`, `support_admin`), session revocation, and audit logging.

## Security Highlights

- Audience-scoped JWTs (`admin` vs public app) and server-side session tracking.
- Parameterized SQLAlchemy ORM queries, sort-column allowlisting, and strict IDOR ownership checks on listings, orders, profiles, and soil reports.
- Magic-byte file upload validation and path-traversal protection.
- Fail-closed production configuration validation, explicit CORS origins, and server-side sliding-window rate limiting.

## Local Development

### 1. Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# Copy .env.example to .env and configure local keys
uvicorn main:app --reload --port 8000
```

### 2. Public Frontend
```bash
cd frontend
npm install
npm run dev
```

### 3. Separate Admin Portal
```bash
cd admin-frontend
npm install
npm run dev
```

### 4. Verification
```bat
scripts\ralph_loop.bat
```
