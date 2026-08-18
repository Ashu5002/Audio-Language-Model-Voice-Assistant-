# Implementation Plan

## 1. Objective
Deliver CampusRide as a secure, scalable campus ride-sharing platform with strong safety controls, audited operations, and policy-compliant data handling.

## 2. Milestones and Dependencies

## Phase 1: Foundation Setup
### Tasks
- Initialize Flutter app and clean architecture folder skeleton.
- Create Firebase projects (`dev`, optional `staging`, `prod`).
- Configure Firebase Auth, Firestore, Cloud Functions, and App Check.
- Define base Firestore schema and security rule scaffolds.

### Dependencies
- Firebase project access and billing readiness.
- Android/iOS app signing configuration for App Check.

### Definition of Done
- App launches with environment configuration.
- Auth and Firestore connectivity validated in development environment.
- App Check enabled and verified for protected resources.

## Phase 2: Authentication and User Access Control
### Tasks
- Implement signup/login and email verification.
- Enforce role mapping:
  - `@college.edu` => full-access student
  - `@gmail.com` => guest view-only
- Add biometric gate for post-login sensitive flow access.

### Dependencies
- Phase 1 completed.
- Device-level biometric capability handling.

### Definition of Done
- Unverified users cannot access full app features.
- Guest users cannot create or book rides.
- Biometric path and fallback behavior tested on supported devices.

## Phase 3: Ride Lifecycle Module
### Tasks
- Build driver create-ride form and validation.
- Build passenger ride search and booking.
- Implement seat inventory and state transition checks.
- Add cancellation handling and reason logging.

### Dependencies
- Phase 2 completed.
- Firestore indexes for search/filter queries.

### Definition of Done
- No overbooking under concurrent booking attempts.
- Ride status transitions are enforced server-side.
- Booking and cancellation events are persisted with timestamps.

## Phase 4: Tracking and Safety
### Tasks
- Implement location updates for active rides.
- Build passenger and admin live map views.
- Add SOS button and incident event pipeline.
- Trigger admin push notifications with incident payload.

### Dependencies
- Phase 3 completed.
- Push notification service configuration.

### Definition of Done
- Live tracking visible only to authorized participants/admin.
- SOS event includes DriverID, PassengerID, RideID, timestamp, map link.
- Incident status workflow available for admin actioning.

## Phase 5: Payments and Settlement
### Tasks
- Integrate Razorpay UPI intent flow.
- Add Cloud Function for payment verification and settlement split.
- Persist immutable transaction records linked to RideID.

### Dependencies
- Phase 3 completed.
- Razorpay account and credentials configured.

### Definition of Done
- Successful ride completion triggers payment flow.
- Settlement split logic applies exactly 90% driver / 10% owner.
- Failed/disputed payments are handled with traceable status.

## Phase 6: Admin Dashboard and Compliance Completion
### Tasks
- Build Streamlit dashboard sections: active rides, SOS queue, enforcement, audit explorer.
- Implement hard-ban action with reason capture.
- Finalize legal and policy document integration.

### Dependencies
- Phases 4 and 5 completed.
- Admin role model and secure backend read policies.

### Definition of Done
- Admin can monitor live operations and process incidents.
- Hard ban and audit search are functional and logged.
- Documentation bundle is complete and internally consistent.

## 3. Testing Strategy

## 3.1 Unit Tests
- Domain entities and use-case validation rules.
- Role gating and permission decision logic.
- Settlement split calculations and validation utilities.

## 3.2 Integration Tests
- Firebase repository behavior for users/rides/bookings.
- Cloud Function payment verification and settlement logs.
- SOS event write + push trigger pipeline.

## 3.3 End-to-End Scenarios
- Student signup -> verify -> biometric login.
- Driver create ride -> passenger book ride -> trip complete.
- Live tracking visibility during active ride.
- Payment completion with transaction persistence.
- SOS incident trigger and admin response path.

## 4. Security Validation Checklist
- [ ] App Check is active for all app-to-backend resource access.
- [ ] Firestore rules prevent unauthorized reads/writes.
- [ ] Guest users are blocked from booking and ride creation actions.
- [ ] Biometric verification does not store or transmit templates.
- [ ] Payment split logic is enforced server-side only.
- [ ] Screenshot restrictions apply on sensitive screens where supported.

## 5. Operational Readiness Checklist
- [ ] Incident runbook validated with mock SOS drill.
- [ ] Audit log retention policy verified at 30 days.
- [ ] Admin ban flow tested and recorded in action logs.
- [ ] Documentation references match implemented modules and data flow.
- [ ] README and setup instructions reproducible by a fresh collaborator.

## 6. Risk Register
- Biometric device variance: handle unsupported devices with secure fallback.
- Network instability during tracking: implement buffered updates and reconnect handling.
- Payment callback mismatch: add idempotency and webhook signature validation.
- Policy drift: map each legal requirement to specific implementation controls.
