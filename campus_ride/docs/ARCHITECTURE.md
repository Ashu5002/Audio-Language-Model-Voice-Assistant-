# Technical Architecture

## 1. System Overview
CampusRide uses a mobile-first architecture with Firebase as the managed backend, Cloud Functions for trusted server logic, Razorpay for payments, and Streamlit for operational administration.

## 2. Technology Stack
- Frontend: Flutter + Dart
- Backend: Firebase Auth, Firestore, Cloud Functions, App Check
- Admin Dashboard: Streamlit (Python)
- Payment: Razorpay UPI intent + server-side settlement logic

## 3. Clean Architecture Layout
```text
/campus_ride
├── /assets
├── /lib
│   ├── /core
│   ├── /data
│   ├── /domain
│   ├── /presentation
│   │   ├── /auth
│   │   ├── /driver
│   │   └── /passenger
│   └── main.dart
├── /functions
└── pubspec.yaml
```

### 3.1 Layer Responsibilities
- `core`: app constants, configuration, security guards, SOS shared utilities.
- `domain`: entities (`User`, `Ride`, `Transaction`) and use cases.
- `data`: Firebase repositories, DTO mapping, Razorpay service adapters.
- `presentation`: UI flows for auth, ride operations, tracking, and payment.

## 4. Backend Architecture

### 4.1 Firebase Auth
- Email/password or federated method with mandatory email verification.
- Role assignment based on domain validation (`@college.edu` full access; `@gmail.com` guest view-only).

### 4.2 Firestore Collections (Suggested)
- `users`
- `rides`
- `bookings`
- `transactions`
- `sos_events`
- `audit_logs`
- `admin_actions`

### 4.3 Cloud Functions
- Validate ride creation and booking transitions.
- Execute payment completion logic.
- Perform 90/10 split settlement and persist immutable transaction log.
- Trigger SOS notifications and escalation hooks.

## 5. Security Architecture
- App Check enabled on all client-exposed Firebase resources.
- Firestore security rules enforce role-based access and ride-level access controls.
- SSL pinning in mobile client.
- Sensitive fields encrypted in transit using modern TLS/AES-256 aligned transport guarantees.
- Screenshot blocking on ride-active, tracking, and payment screens.

## 6. Real-Time Tracking Architecture
- Driver app pushes location updates during active rides.
- Firestore listeners/stream updates provide low-latency map updates to passenger and admin views.
- Access scoping ensures only authorized parties for a RideID can fetch live location points.

## 7. Payment Architecture
- Client initiates Razorpay UPI intent on ride completion.
- Payment callback/webhook validated by Cloud Functions.
- Backend computes split disbursement:
  - Driver: 90%
  - Owner: 10%
- Final settlement state persisted with audit metadata.

## 8. Admin Dashboard Architecture (Streamlit)
- Read-only operational views: active rides, live map, payment status.
- Controlled admin actions: hard ban, incident tagging, case closure comments.
- Incident view joins `sos_events`, `rides`, `users`, and `audit_logs`.

## 9. Logging, Audit, and Retention
- Every ride linked to a unique RideID.
- Route and key events retained for 30 days in `audit_logs`.
- Admin actions (ban/unban/suspension) are append-only with actor metadata.

## 10. Deployment and Environments
- `dev`, `staging`, and `prod` Firebase projects recommended.
- Secrets managed via environment config (not in source).
- Cloud Functions CI/CD should include linting, tests, and deployment gates.
