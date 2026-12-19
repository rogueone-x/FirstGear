import {
  CalendarDays,
  Car,
  ChartColumn,
  CircleGauge,
  Clock,
  House,
  IdCard,
  TrendingUp,
  UserRound,
  Users,
} from 'lucide-react'
import { createBrowserRouter, Link } from 'react-router'
import { GoHome, RoleSection } from '@/app/guards'
import { LoginPage } from '@/app/LoginPage'
import { SetPassword } from '@/app/SetPassword'
import { SharedProgress } from '@/features/share/Sharing'
import { DesktopShell, type NavItem, PhoneShell } from '@/app/shells'
import { Today as InstructorToday } from '@/features/instructor/Today'
import { Hours as InstructorHours } from '@/features/instructor/Hours'
import { Home as LearnerHome } from '@/features/learner/Home'
import { Lessons as LearnerLessons } from '@/features/learner/Lessons'
import { Licence as LearnerLicence } from '@/features/learner/Licence'
import { Preferences as LearnerPreferences } from '@/features/learner/Preferences'
import { Progress as LearnerProgress } from '@/features/learner/Progress'
import { Enquiries, EnquiryDetail } from '@/features/office/Enquiries'
import { Business as OfficeBusiness } from '@/features/office/Business'
import { Instructors as OfficeInstructors } from '@/features/office/Instructors'
import { Learner as OfficeLearner } from '@/features/office/Learner'
import { LearnerBill } from '@/features/office/LearnerBill'
import { Learners as OfficeLearners } from '@/features/office/Learners'
import { PlaceLesson as OfficePlaceLesson } from '@/features/office/PlaceLesson'
import { RecoveryPlan as OfficeRecoveryPlan } from '@/features/office/RecoveryPlan'
import { Today as OfficeToday } from '@/features/office/Today'
import { VehiclePage, Vehicles as OfficeVehicles } from '@/features/office/Vehicles'
import { Button } from '@/shared/ui/button'
import { EmptyScreen } from '@/shared/ui/empty-screen'

const learnerNav: NavItem[] = [
  { to: '/learner', label: 'Home', icon: House },
  { to: '/learner/lessons', label: 'Lessons', icon: CalendarDays },
  { to: '/learner/progress', label: 'Progress', icon: TrendingUp },
  { to: '/learner/licence', label: 'Licence & Bill', icon: IdCard },
]

const instructorNav: NavItem[] = [
  { to: '/instructor', label: 'Today', icon: CalendarDays },
  { to: '/instructor/hours', label: 'My hours', icon: Clock },
]

const officeNav: NavItem[] = [
  { to: '/office', label: 'Today', icon: CircleGauge },
  { to: '/office/learners', label: 'Learners', icon: Users },
  { to: '/office/instructors', label: 'Instructors', icon: UserRound },
  { to: '/office/vehicles', label: 'Vehicles', icon: Car },
  { to: '/office/business', label: 'Business', icon: ChartColumn },
]

// Replace an EmptyScreen below with the real one from features/ when its ticket is built.
export const router = createBrowserRouter([
  { path: '/', element: <GoHome /> },
  { path: '/login', element: <LoginPage /> },
  { path: '/set-password', element: <SetPassword /> },
  { path: '/p/:token', element: <SharedProgress /> },
  {
    path: '/learner',
    element: <RoleSection role="learner" shell={PhoneShell} nav={learnerNav} />,
    children: [
      { index: true, element: <LearnerHome /> },
      { path: 'lessons', element: <LearnerLessons /> },
      { path: 'progress', element: <LearnerProgress /> },
      { path: 'preferences', element: <LearnerPreferences /> },
      {
        path: 'licence',
        element: <LearnerLicence />,
      },
    ],
  },
  {
    path: '/instructor',
    element: <RoleSection role="instructor" shell={PhoneShell} nav={instructorNav} />,
    children: [
      { index: true, element: <InstructorToday /> },
      { path: 'hours', element: <InstructorHours /> },
    ],
  },
  {
    path: '/office',
    element: <RoleSection role="office" shell={DesktopShell} nav={officeNav} />,
    children: [
      { index: true, element: <OfficeToday /> },
      {
        path: 'learners',
        element: <OfficeLearners />,
      },
      { path: 'learners/:learnerId', element: <OfficeLearner /> },
      { path: 'learners/:learnerId/bill', element: <LearnerBill /> },
      { path: 'learners/enquiries/new', element: <Enquiries /> },
      { path: 'learners/enquiries/:id', element: <EnquiryDetail /> },
      { path: 'instructors', element: <OfficeInstructors /> },
      { path: 'recovery-plans/:planId', element: <OfficeRecoveryPlan /> },
      { path: 'unplaced-lessons/:unplacedId', element: <OfficePlaceLesson /> },
      { path: 'vehicles', element: <OfficeVehicles /> },
      { path: 'vehicles/:vehicleId', element: <VehiclePage /> },
      {
        path: 'business',
        element: <OfficeBusiness />,
      },
    ],
  },
  {
    path: '*',
    element: (
      <main className="mx-auto max-w-sm p-4">
        <EmptyScreen title="Page not found">
          There is nothing at this address.
        </EmptyScreen>
        <Button asChild className="mt-4 h-11">
          <Link to="/">Go to your home</Link>
        </Button>
      </main>
    ),
  },
])
