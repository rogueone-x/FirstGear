import { CalendarCheck, CalendarDays, Car, ChartColumn, CircleGauge, Clock, GraduationCap, TrendingUp, Users } from 'lucide-react'
import { createBrowserRouter, Navigate } from 'react-router'
import { GoHome, NotFound, RoleSection } from '@/app/guards'
import { JoinPage } from '@/app/JoinPage'
import { LoginPage } from '@/app/LoginPage'
import { SetPassword } from '@/app/SetPassword'
import { DesktopShell, type NavItem, PhoneShell } from '@/app/shells'
import { Hours } from '@/features/instructor/Hours'
import { IncidentPage } from '@/features/instructor/IncidentPage'
import { LessonPage as InstructorLesson } from '@/features/instructor/LessonPage'
import { Today as InstructorToday } from '@/features/instructor/Today'
import { BillPage, Course, Joining, LicenceAlias, Test } from '@/features/learner/Course'
import { Home as LearnerToday } from '@/features/learner/Home'
import { LessonPage as LearnerLesson } from '@/features/learner/LessonPage'
import { Book, DraftReview, Lessons } from '@/features/learner/Lessons'
import { Practice } from '@/features/learner/Practice'
import { Preferences } from '@/features/learner/Preferences'
import { Progress, Share } from '@/features/learner/Progress'
import { Business } from '@/features/office/Business'
import { EnquiryDetail, NewEnquiry } from '@/features/office/Enquiries'
import { InstructorPage, NewInstructor } from '@/features/office/Instructors'
import { Learner, LearnerJoining, LearnerProgress, LearnerSchedule } from '@/features/office/Learner'
import { LearnerBill } from '@/features/office/LearnerBill'
import { LearnerTests } from '@/features/office/LearnerTests'
import { People } from '@/features/office/People'
import { PlaceLesson } from '@/features/office/PlaceLesson'
import { RecoveryPlan } from '@/features/office/RecoveryPlan'
import { ScheduledLesson } from '@/features/office/ScheduledLesson'
import { Today as OfficeToday } from '@/features/office/Today'
import { VehiclePage, Vehicles } from '@/features/office/Vehicles'
import { SharedProgress } from '@/features/share/Sharing'

const learnerNav: NavItem[] = [
  { to: '/learner', label: 'Today', icon: CalendarCheck },
  { to: '/learner/lessons', label: 'Schedule', icon: CalendarDays, also: ['/learner/preferences'] },
  { to: '/learner/progress', label: 'Progress', icon: TrendingUp },
  { to: '/learner/course', label: 'Course', icon: GraduationCap },
]

const instructorNav: NavItem[] = [
  { to: '/instructor', label: 'Today', icon: CalendarDays },
  { to: '/instructor/hours', label: 'My hours', icon: Clock },
]

const officeNav: NavItem[] = [
  { to: '/office', label: 'Today', icon: CircleGauge },
  { to: '/office/people', label: 'People', icon: Users, also: ['/office/learners', '/office/instructors'] },
  { to: '/office/vehicles', label: 'Fleet', icon: Car },
  { to: '/office/business', label: 'Business', icon: ChartColumn },
]

export const router = createBrowserRouter([
  { path: '/', element: <GoHome /> },
  { path: '/login', element: <LoginPage /> },
  { path: '/join', element: <JoinPage /> },
  { path: '/set-password', element: <SetPassword /> },
  { path: '/p/:token', element: <SharedProgress /> },
  {
    path: '/learner',
    element: <RoleSection role="learner" shell={PhoneShell} nav={learnerNav} />,
    children: [
      { index: true, element: <LearnerToday /> },
      { path: 'lessons', element: <Lessons /> },
      { path: 'lessons/book', element: <Book /> },
      { path: 'lessons/draft', element: <DraftReview /> },
      { path: 'lessons/:lessonId', element: <LearnerLesson /> },
      { path: 'progress', element: <Progress /> },
      { path: 'progress/practice', element: <Practice /> },
      { path: 'progress/share', element: <Share /> },
      { path: 'course', element: <Course /> },
      { path: 'course/joining', element: <Joining /> },
      { path: 'course/test', element: <Test /> },
      { path: 'course/bill', element: <BillPage /> },
      { path: 'preferences', element: <Preferences /> },
      // Addresses in messages already sent, which the server still sends.
      { path: 'licence', element: <LicenceAlias /> },
    ],
  },
  {
    path: '/instructor',
    element: <RoleSection role="instructor" shell={PhoneShell} nav={instructorNav} />,
    children: [
      { index: true, element: <InstructorToday /> },
      { path: 'lessons/:lessonId', element: <InstructorLesson /> },
      { path: 'incidents/:planId', element: <IncidentPage /> },
      { path: 'hours', element: <Hours /> },
    ],
  },
  {
    path: '/office',
    element: <RoleSection role="office" shell={DesktopShell} nav={officeNav} />,
    children: [
      { index: true, element: <OfficeToday /> },
      { path: 'recovery-plans/:planId', element: <RecoveryPlan /> },
      { path: 'unplaced-lessons/:unplacedId', element: <PlaceLesson /> },
      { path: 'schedule/lessons/:lessonId', element: <ScheduledLesson /> },
      { path: 'people', element: <People /> },
      { path: 'learners', element: <Navigate replace to="/office/people?view=learners" /> },
      { path: 'instructors', element: <Navigate replace to="/office/people?view=instructors" /> },
      { path: 'learners/enquiries/new', element: <NewEnquiry /> },
      { path: 'learners/enquiries/:id', element: <EnquiryDetail /> },
      { path: 'learners/:learnerId', element: <Learner /> },
      { path: 'learners/:learnerId/schedule', element: <LearnerSchedule /> },
      { path: 'learners/:learnerId/progress', element: <LearnerProgress /> },
      { path: 'learners/:learnerId/joining', element: <LearnerJoining /> },
      { path: 'learners/:learnerId/tests', element: <LearnerTests /> },
      { path: 'learners/:learnerId/bill', element: <LearnerBill /> },
      { path: 'instructors/new', element: <NewInstructor /> },
      { path: 'instructors/:instructorId', element: <InstructorPage /> },
      { path: 'vehicles', element: <Vehicles /> },
      { path: 'vehicles/:vehicleId', element: <VehiclePage /> },
      { path: 'business', element: <Business /> },
    ],
  },
  { path: '*', element: <NotFound /> },
])
