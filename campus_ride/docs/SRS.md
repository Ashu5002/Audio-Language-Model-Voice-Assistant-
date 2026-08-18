# Software Requirements Specification (SRS)

## 1. Purpose
CampusRide is a campus-focused ride-sharing platform for students. The system enables safe, authenticated ride creation, booking, tracking, and payment settlement while maintaining strong privacy and safety controls.

## 2. Scope
- Mobile app for student drivers and passengers.
- Firebase-backed backend services for auth, data, and automation.
- Admin safety console for operations, emergency handling, and enforcement.

## 3. User Roles
- Student Driver (`@college.edu`): create rides, manage seats, complete rides.
- Student Passenger (`@college.edu`): discover rides, book seats, pay after completion.
- Guest Viewer (`@gmail.com`): view-only mode, no booking or ride creation.
- Admin/Owner: monitor live rides, handle SOS, enforce bans, audit history.

## 4. Functional Requirements

### 4.1 User Module
- FR-USER-01: Users register with email and role selection.
- FR-USER-02: `@college.edu` accounts are eligible for full access.
- FR-USER-03: `@gmail.com` accounts are forced to view-only guest mode.
- FR-USER-04: Profile includes college ID, contact info, emergency contact, and role.

### 4.2 Authentication Module
- FR-AUTH-01: Multi-factor login requires verified email and biometric unlock.
- FR-AUTH-02: Biometric authentication uses device-native FaceID/Fingerprint.
- FR-AUTH-03: Biometric templates are never transmitted or stored by backend services.
- FR-AUTH-04: If biometric is unavailable, secure fallback is app PIN with re-verification.

### 4.3 Ride Module
- FR-RIDE-01: Driver can create ride with origin, destination, departure time, and seat count.
- FR-RIDE-02: Passenger can search and book available rides.
- FR-RIDE-03: Seat inventory decrements on successful booking and cannot go below zero.
- FR-RIDE-04: Ride lifecycle states: `CREATED -> BOOKED -> IN_PROGRESS -> COMPLETED -> CLOSED`.
- FR-RIDE-05: Ride cancellation policy logs actor, timestamp, and reason.

### 4.4 Real-Time Tracking
- FR-TRACK-01: Driver location updates are published during `IN_PROGRESS` rides.
- FR-TRACK-02: Booked passenger and Admin can view live driver location.
- FR-TRACK-03: Tracking link is associated with RideID and expires after ride closure.

### 4.5 Payment Module
- FR-PAY-01: On ride completion, app initiates UPI payment via Razorpay intent flow.
- FR-PAY-02: Settlement is server-side only through Cloud Functions.
- FR-PAY-03: Automated split must be 90% to driver and 10% to owner account.
- FR-PAY-04: Payment transaction status is stored with RideID and payer/payee metadata.

### 4.6 Safety Module
- FR-SAFE-01: SOS button is available on active ride screens.
- FR-SAFE-02: SOS trigger sends push alert to Admin and college security contacts.
- FR-SAFE-03: SOS payload includes DriverID, PassengerID, RideID, timestamp, and live map link.

## 5. Non-Functional Requirements

### 5.1 Security
- NFR-SEC-01: TLS everywhere with SSL pinning in mobile clients.
- NFR-SEC-02: Sensitive data in transit uses AES-256 compliant encryption standards.
- NFR-SEC-03: Screenshot capture is blocked on ride and payment-sensitive screens.
- NFR-SEC-04: App Check is mandatory for backend API/resource access.

### 5.2 Scalability and Performance
- NFR-SCALE-01: Support at least 1,000 concurrent campus users.
- NFR-SCALE-02: Core read/write operations should complete within acceptable mobile latency (< 2s target for common actions).
- NFR-SCALE-03: Real-time tracking refresh should remain responsive during peak class hours.

### 5.3 Reliability and Auditability
- NFR-REL-01: Critical ride and payment events are idempotent and logged.
- NFR-REL-02: Ride route audit logs are retained for 30 days.
- NFR-REL-03: System records admin enforcement actions (ban/unban) with reason.

### 5.4 Safety and Compliance
- NFR-SAFE-01: SOS notifications must be delivered with high priority push settings.
- NFR-SAFE-02: Data sharing is restricted to booked ride participants and authorized admin.

## 6. Data Requirements
- User entity: `userId`, `email`, `role`, `collegeId`, `status`.
- Ride entity: `rideId`, `driverId`, `passengerIds`, `route`, `status`, `timestamps`.
- Transaction entity: `transactionId`, `rideId`, `amount`, `split`, `status`.
- Audit entity: route snapshots, admin actions, and SOS events for 30 days.

## 7. Assumptions and Constraints
- CampusRide is intended for campus-bound ride sharing among verified students.
- Device must support GPS; biometric support depends on hardware/OS.
- Payment feature depends on Razorpay account readiness and compliance checks.

## 8. Acceptance Criteria (Module-Level)
- User/Auth: Only verified `.edu` users receive full permissions; guest mode cannot book/create rides.
- Ride: No overbooking occurs; state transitions are validated server-side.
- Tracking: Passenger/Admin can view live location only for active booked rides.
- Payment: 90/10 split is enforced from backend logic, not client input.
- Safety: SOS creates notification, immutable log entry, and admin-visible incident record.
