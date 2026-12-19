# First Gear – Driving School Management System

A centralized ERP platform for managing learner enrollment, lesson scheduling, progress tracking, licence processing, fleet management, and financial operations.

## Team 60

- Abhijith R Pillai (Leader)
- Aadith Anil
- Amala B
- Ajul T.M

## 1. Required Features (P0)

### Authentication and CRM
- Role-based access: Admin, Owner, Instructor, Learner and Guardian.
- Enquiry management from calls, WhatsApp and walk-ins.
- Trial lesson booking and enquiry-to-enrollment conversion.
- Learner profiles, previous experience, pickup location and instructor preferences.
- Document collection, verification and digital enrollment forms.
- Searchable learner history and course management.

### Scheduling
- Self-service lesson booking, cancellation and rescheduling.
- Instructor shifts, breaks, leaves and vehicle availability.
- Conflict-free instructor, vehicle and learner allocation.
- Course-specific lesson duration and automatic lesson credit tracking.
- Late cancellation policy (less than 3 hours).
- Extra lesson booking and billing.
- Automatic reassignment during vehicle breakdowns or instructor absence.
- Admin approval and manual scheduling override.

### Learning and Progress
- Course syllabus, theory classes and simulator session tracking.
- Skill-wise assessment and instructor feedback.
- Completed and remaining lesson tracking.
- Shared learner progress and instructor handover.
- Guardian access with learner consent.
- Road signs and traffic rules practice tests.
- Instructor-approved test readiness assessment.

### Licence Management
- Document verification and licence status tracking.
- Automatic 30-day driving test eligibility calculation.
- Six-month learner's licence validity tracking.
- RTO appointment records and expiry reminders.
- Test-day vehicle reservation.
- Failed test, retraining and retest workflow.
- Review request and next course recommendation after passing.

### Fleet Management
- Vehicle registration, insurance, RC, PUC and permits.
- Maintenance, service and renewal reminders.
- Vehicle availability and assignment history.
- Accident and breakdown records.
- Fuel, repair and insurance expenses.
- Driver usage logs and traffic fine tracing.
- Automatic replacement vehicle allocation.

### Instructor Management
- Instructor profiles, shifts and leave management.
- Assigned lesson timetable.
- Lesson attendance and completion tracking.
- Verified teaching hours and hourly salary calculation.

### Finance
- Course fees, installments and outstanding balances.
- Cash, card and UPI payment records.
- GST invoice generation.
- Separate government licence fees and school charges.
- Extra lesson billing, refunds and adjustments.
- Instructor salaries and vehicle expenses.
- Daily, weekly and monthly financial reports.

### Communication
- Lesson and test date reminders.
- Licence, insurance and service expiry alerts.
- Breakdown and rescheduling notifications.
- Payment and enquiry follow-up reminders.
- Centralized in-app notification system.

### Owner Dashboard
- Revenue by course and reporting period.
- Outstanding payments and operating expenses.
- Enquiry conversion rate.
- First-attempt test pass rate.
- Vehicle running costs and breakdown frequency.
- Instructor teaching hours.
- PDF and CSV report exports.

## 2. Highly Useful Features (P1)

- Intelligent slot ranking based on learner preferences.
- Previous instructor and vehicle preference.
- Preferred course completion deadline.
- Automatic timetable generation with admin approval.
- Waiting list and automatic vacant slot allocation.
- Booking and rescheduling limits.
- Pickup travel time and lesson buffers.
- Enquiry prioritization and duplicate detection.
- Personalized lesson plans based on weak driving skills.
- Radar charts for skill assessment.
- Randomized practice tests and topic-wise performance.
- Course switching without losing learner history.
- QR-based attendance and lesson check-in.
- Instructor overtime and workload tracking.
- Digital pre-drive safety checklist.
- Vehicle and instructor utilization analytics.
- Cost per kilometre and cost per lesson.
- Course and vehicle profitability analysis.
- Capacity planning and resource bottleneck detection.
- Historical financial comparisons.
- Centralized automation engine.

## 3. Optional Features (P2)

- GPS tracking during active lessons.
- Individual learner and vehicle route history.
- Training activity and pickup demand heatmaps.
- Live fleet location dashboard.
- Pickup route optimization.
- Offline instructor mode.
- Online payment gateway.
- WhatsApp Business integration.
- Website FAQs and internal messaging.
- OCR-based document extraction.
- Multilingual practice tests.
- Adaptive quiz difficulty.
- Configurable automation rules.
- Demand forecasting.

## 4. Future Scope (P3)

- Biometric attendance.
- Call recording and telephony integration.
- Authorized RTO and DigiLocker integration.
- IoT-based vehicle monitoring.
- Predictive vehicle maintenance.
- ML-based driving performance prediction.
- Full double-entry accounting.
- Native mobile application for background GPS tracking.

## 5. Scheduling Engine

### Hard Constraints

- No overlapping instructor, vehicle or learner bookings.
- Valid licence and vehicle documents.
- Correct vehicle category and qualified instructor.
- Instructor shifts, breaks and leaves.
- School operating hours and travel buffers.
- Mandatory learner accessibility and safety requirements.

### Soft Constraints

- Preferred time and instructor.
- Previous instructor and vehicle.
- Pickup proximity.
- Balanced instructor workload.
- Preferred course completion deadline.
- Minimum travel time.

### Scheduling Workflow

1. Generate candidate slots.
2. Filter using hard constraints.
3. Score slots using learner preferences.
4. Rank suitable slots.
5. Obtain learner or admin confirmation.
6. Revalidate and reserve resources atomically.

### Suggested Algorithms

| Problem | Algorithm |
|---|---|
| Booking conflicts | Interval overlap detection |
| Slot recommendation | Weighted scoring |
| Waiting list | Priority queue |
| Breakdown recovery | Constraint filtering and ranking |
| Timetable generation | CP-SAT optimization |
| Pickup optimization | Vehicle Routing Problem |
| Personalized learning | Weighted skill-gap scoring |
| Capacity planning | Resource demand analysis |

Safety and eligibility constraints must never be overridden by preference scores.

## 6. Automation Engine

Architecture: Event -> Condition -> Action

| Event | Automated Action |
|---|---|
| Unattended enquiry | Remind office staff |
| Trial completed | Create enrollment follow-up |
| Lesson approaching | Send reminder |
| Late cancellation | Deduct lesson credit |
| Lesson completed | Update credits and progress |
| Credits exhausted | Offer extra lesson purchase |
| Slot becomes vacant | Notify waiting list |
| Vehicle breakdown | Find replacement and create repair ticket |
| Instructor absent | Find replacement instructor |
| Insurance expired | Block vehicle bookings |
| Licence issued | Calculate eligibility dates |
| Licence approaching expiry | Notify learner and staff |
| Driving test failed | Initiate retraining and retest |
| Driving test passed | Request review and suggest next course |
| Payment overdue | Send payment reminder |
| Capacity threshold reached | Alert owner |
| Month completed | Generate financial report |

## 7. Suggested Tech Stack

### Core Stack

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI | Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT, Argon2 |
| Authorization | RBAC |
| Deployment | Docker Compose |
| Version control | Git, GitHub |

### Supporting Technologies

| Purpose | Technology |
|---|---|
| Routing | React Router |
| Server state | TanStack Query |
| Forms | React Hook Form |
| Validation | Zod, Pydantic |
| Calendar | FullCalendar |
| Charts and radar charts | Recharts |
| Scheduling optimization | Google OR-Tools |
| Background tasks | APScheduler |
| Event queue | PostgreSQL Outbox |
| Real-time updates | WebSockets |
| Email | SMTP |
| Push notifications | Web Push / FCM |
| PDF generation | ReportLab |
| Signature capture | Signature Pad |
| Document storage | Private local storage / MinIO |
| QR generation | Python qrcode |
| QR scanning | html5-qrcode |
| API documentation | Swagger / OpenAPI |
| Testing | Pytest, Vitest, Playwright |
| CI/CD | GitHub Actions |

### Optional Technologies

| Purpose | Technology |
|---|---|
| GPS tracking | Geolocation API |
| Maps | Leaflet, OpenStreetMap |
| Heatmaps | Leaflet.heat |
| Geospatial queries | PostGIS |
| Route optimization | OSRM, OR-Tools |
| Offline storage | PWA, IndexedDB |
| Payments | Razorpay |
| OCR | Tesseract |
| Multilingual support | i18next |
| Advanced task queue | Celery, Redis |
| WhatsApp | WhatsApp Business Cloud API |

## 8. System Architecture

Use a modular monolith with event-driven background processing.

Frontend (React)
    |
REST API / WebSockets
    |
Backend (FastAPI)
    |
    |-- Authentication
    |-- CRM and Enrollment
    |-- Scheduling Engine
    |-- Learning and Assessments
    |-- Licence Management
    |-- Fleet Management
    |-- Instructor Management
    |-- Finance and Analytics
    |-- Automation Engine
    |-- Notification Service
    |
PostgreSQL + Private File Storage

## 9. Core Database Tables

- users, roles, permissions
- enquiries, followups, learners, guardians
- courses, enrollments, documents
- instructors, shifts, leaves, attendance
- lessons, resource_reservations, waiting_lists
- skills, assessments, quizzes, quiz_attempts
- licences, rto_appointments, test_results
- vehicles, maintenance, fuel_logs, incidents, fines
- invoices, invoice_items, payments, refunds, expenses
- credit_ledger, salary_records
- events, notifications, audit_logs

## 10. Business KPIs

- Enquiry conversion rate
- First-attempt pass rate
- Vehicle utilization
- Instructor utilization
- Cancellation rate
- Cost per kilometre
- Cost per lesson
- Payment collection rate
- Breakdown recovery rate
- Revenue and profitability by course
- Operating profit
- Available training capacity

## 11. Risks and Solutions

| Risk | Solution |
|---|---|
| Concurrent bookings | Database transactions and exclusion constraints |
| Duplicate payments | Idempotency keys and reconciliation |
| Duplicate automation execution | Unique event IDs |
| Incorrect lesson credits | Transactional credit ledger |
| Unauthorized data access | RBAC and ownership validation |
| Expired vehicle documents | Automatic booking restrictions |
| Incorrect financial calculations | Integer paise or fixed-precision decimals |
| Course price changes | Enrollment price snapshots |
| Unfair waiting lists | Transparent priority rules |
| Incorrect skill assessments | Standardized assessment rubric |
| Incorrect test readiness | Instructor approval |
| False attendance | Verified check-in and check-out |
| Incorrect fine attribution | Driver handover logs and manual verification |
| GPS privacy concerns | Consent and session-limited tracking |
| GPS inaccuracies | Coordinate filtering |
| Network failure | Persistent jobs, retries and offline storage |
| External API failure | Manual fallback |
| Excessive notifications | Preferences and rate limits |
| Unauthorized financial changes | Audit logs and immutable transaction history |

## 12. Development Guidelines

- Prioritize P0 features before optional enhancements.
- Use dynamic database-driven data instead of static JSON.
- Keep course prices, durations, cancellation rules and fees configurable.
- Validate inputs on both frontend and backend.
- Enforce booking constraints at the database level.
- Preserve historical records and financial transactions.
- Use secure document storage and role-based access.
- Maintain audit logs for sensitive operations.
- Keep external integrations optional.
- Do not claim direct RTO integration without authorization.
- Verify GST rules before production deployment.
- Do not guarantee background GPS tracking through a browser.
- Avoid unnecessary ML, LLMs, microservices and complex infrastructure.
- Maintain a responsive, consistent and accessible UI.
- Use Git branches, pull requests and shared API contracts.

## 13. Key Differentiators

1. Intelligent constraint-based scheduling.
2. Automatic vehicle and instructor disruption recovery.
3. Personalized skill-based learning.
4. Cross-module automation engine.
5. Capacity planning and profitability analytics.
6. GPS-based route and heatmap analytics (optional).

## 14. Development Order

1. Database schema, authentication and shared UI.
2. CRM, enrollment, instructor and vehicle management.
3. Scheduling engine and lesson credit management.
4. Learning, assessments and licence management.
5. Finance, invoices and owner dashboard.
6. Automation, notifications and breakdown recovery.
7. Intelligent recommendations and capacity planning.
8. Optional GPS, heatmaps and external integrations.
