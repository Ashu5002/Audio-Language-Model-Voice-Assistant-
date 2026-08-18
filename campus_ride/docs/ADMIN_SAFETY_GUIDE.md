# Safety First Admin Guide

## 1. Purpose
This guide defines how CampusRide administrators respond to safety incidents, enforce policy, and maintain ride audit controls.

## 2. Admin Responsibilities
- Monitor live ride activity and flagged events.
- Respond to SOS incidents immediately.
- Enforce account bans when safety policy violations are confirmed.
- Maintain operational records for review and escalation.

## 3. Emergency Protocol (SOS)

### 3.1 Trigger Event
When a user taps SOS during an active ride, system must generate:
- High-priority push notification to Admin.
- Incident record in `sos_events`.
- Linked context payload:
  - DriverID
  - PassengerID
  - RideID
  - Timestamp
  - Live Map Link

### 3.2 Admin Response SLA
- Acknowledge alert within 60 seconds.
- Open incident details and verify active location stream.
- Contact college security or emergency coordinator per policy.
- Mark response stage (`ACKNOWLEDGED`, `IN_PROGRESS`, `ESCALATED`, `CLOSED`).

### 3.3 Escalation Matrix
- Level 1: Admin direct outreach to ride parties.
- Level 2: Notify college security control room.
- Level 3: Contact local emergency response if immediate threat exists.

## 4. User Enforcement Policy

### 4.1 Hard Ban Authority
Admin may hard-ban a college ID when:
- A validated safety report is filed.
- Identity misuse or account sharing is confirmed.
- Severe conduct violation is evidenced.

### 4.2 Hard Ban Procedure
- Record evidence references in `admin_actions`.
- Set user status to `HARD_BANNED`.
- Invalidate active sessions and block future sign-ins.
- Notify affected user per institutional policy.

## 5. Ride Audit Controls
- Every ride must have a unique RideID.
- Route snapshots and key state transitions are logged under the same RideID.
- Audit records are retained for 30 days.
- Access to audit data is restricted to authorized admin roles only.

## 6. Incident Documentation Standards
- All incidents must include timeline, action owner, and decision rationale.
- No incident should be closed without a final resolution note.
- If no violation is found, close as `NO_ACTION` with justification.

## 7. Operational Checks (Daily)
- Validate SOS notification channel health.
- Verify live map stream availability.
- Review pending incidents older than 24 hours.
- Spot-check ban logs for completeness and policy compliance.

## 8. Security and Privacy Boundaries
- Admin views only data necessary for safety operations.
- Biometric data is never visible in admin tools.
- Ride data sharing remains scoped to relevant participants and authorized responders.

## 9. Recommended Admin Dashboard Sections
- Live Operations (active rides, statuses, route map)
- SOS Queue (new/active/escalated incidents)
- Enforcement Console (search user, apply hard ban, audit actions)
- Ride Audit Explorer (RideID-based search for last 30 days)
