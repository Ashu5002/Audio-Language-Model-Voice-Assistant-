# CampusRide

CampusRide is a secure campus ride-sharing application designed for student mobility and safety.  
It combines verified student onboarding, ride booking, live tracking, SOS workflows, and digital payments.

## Tech Stack
- Flutter + Dart (mobile app)
- Firebase (Auth, Firestore, Cloud Functions, App Check)
- Razorpay (UPI payment flow and settlement)
- Streamlit (admin safety dashboard)

## Project Structure
```text
/campus_ride
├── /assets
├── /docs
│   ├── SRS.md
│   ├── ARCHITECTURE.md
│   ├── ADMIN_SAFETY_GUIDE.md
│   ├── IMPLEMENTATION_PLAN.md
│   └── /legal
│       ├── PRIVACY_POLICY.md
│       └── TERMS_OF_SERVICE.md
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

## Core Features
- College-verified authentication and guest-view mode.
- Driver ride creation and passenger booking workflow.
- Live GPS tracking for booked participants and admin visibility.
- SOS emergency escalation pipeline with incident logging.
- Razorpay-based payment on completion with backend split settlement.

## Security and Compliance Highlights
- App Check for backend abuse protection.
- SSL pinning and transport-layer encryption practices.
- Biometric verification performed on-device.
- Screen capture restrictions on sensitive ride/payment views.
- 30-day ride audit retention for safety and dispute handling.

## Quick Setup (Implementation Order)
1. Initialize Flutter project and enforce clean architecture folders.
2. Configure Firebase project, Auth providers, Firestore, and App Check.
3. Build auth/profile module with `.edu` role gating and guest restrictions.
4. Implement ride creation, booking, and lifecycle transitions.
5. Add live location and SOS workflows.
6. Implement Razorpay flow plus Cloud Function settlement split.
7. Build Streamlit admin dashboard for live ops, SOS, bans, and audit search.

## Documentation
- Product requirements: `docs/SRS.md`
- Technical architecture: `docs/ARCHITECTURE.md`
- Safety operations: `docs/ADMIN_SAFETY_GUIDE.md`
- Implementation roadmap: `docs/IMPLEMENTATION_PLAN.md`
- Legal docs: `docs/legal/PRIVACY_POLICY.md`, `docs/legal/TERMS_OF_SERVICE.md`

## MCA Project Review Checklist
- [ ] SRS aligns with implemented features.
- [ ] Security controls demonstrated (App Check, access rules, biometric gate).
- [ ] End-to-end ride demo completed (create -> book -> track -> pay).
- [ ] SOS scenario and admin response flow demonstrated.
- [ ] Legal/compliance documentation included in final submission.
