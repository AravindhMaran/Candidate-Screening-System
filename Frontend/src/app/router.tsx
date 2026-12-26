import { Briefcase, FileText, LayoutDashboard, Tags, UsersRound } from "lucide-react";
import { Navigate, type RouteObject } from "react-router";

import { AppLayout } from "@/app/layouts/AppLayout";
import { FocusLayout } from "@/app/layouts/FocusLayout";
import { AdminOpeningsPage } from "@/app/pages/admin/AdminOpeningsPage";
import { CandidatePage } from "@/app/pages/admin/CandidatePage";
import { CandidatesPage } from "@/app/pages/admin/CandidatesPage";
import { DashboardPage } from "@/app/pages/admin/DashboardPage";
import { EditOpeningPage } from "@/app/pages/admin/EditOpeningPage";
import { EditResumePage } from "@/app/pages/admin/EditResumePage";
import { QuestionsPage } from "@/app/pages/admin/QuestionsPage";
import { SkillsPage } from "@/app/pages/admin/SkillsPage";
import { UsersPage } from "@/app/pages/admin/UsersPage";
import { ErrorPage } from "@/app/pages/ErrorPage";
import { HomePage } from "@/app/pages/HomePage";
import { LoginPage } from "@/app/pages/LoginPage";
import { NotFoundPage } from "@/app/pages/NotFoundPage";
import { ApplicationPage } from "@/app/pages/user/ApplicationPage";
import { ApplicationsPage } from "@/app/pages/user/ApplicationsPage";
import { OpeningPage } from "@/app/pages/user/OpeningPage";
import { OpeningsPage } from "@/app/pages/user/OpeningsPage";
import { QuizPage } from "@/app/pages/user/QuizPage";
import { ResumePage } from "@/app/pages/user/ResumePage";
import { RequireRole } from "@/features/auth/components/RequireRole";

const userLinks = [
  { to: "/openings", label: "Openings", icon: Briefcase },
  { to: "/applications", label: "My applications", icon: FileText, also: "/resumes" },
];
const adminLinks = [
  { to: "/admin/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/admin/openings", label: "Openings", icon: Briefcase, also: "/admin/applications" },
  { to: "/admin/skills", label: "Skills", icon: Tags },
  { to: "/admin/users", label: "Users", icon: UsersRound },
];

export const routes: RouteObject[] = [
  {
    errorElement: <ErrorPage />,
    children: [
      { path: "/", element: <HomePage /> },
      { path: "/login", element: <LoginPage /> },
      {
        element: <RequireRole role="user" />,
        children: [
          {
            element: <AppLayout links={userLinks} />,
            children: [
              { path: "/openings", element: <OpeningsPage /> },
              { path: "/openings/:openingId", element: <OpeningPage /> },
              { path: "/applications", element: <ApplicationsPage /> },
              { path: "/applications/:applicationId", element: <ApplicationPage /> },
              { path: "/resumes/:resumeId", element: <ResumePage /> },
            ],
          },
          {
            element: <FocusLayout />,
            children: [{ path: "/applications/:applicationId/quiz", element: <QuizPage /> }],
          },
        ],
      },
      {
        path: "/admin",
        element: <RequireRole role="admin" />,
        children: [
          {
            element: <AppLayout links={adminLinks} />,
            children: [
              { index: true, element: <Navigate to="/admin/dashboard" replace /> },
              { path: "dashboard", element: <DashboardPage /> },
              { path: "openings", element: <AdminOpeningsPage /> },
              { path: "openings/new", element: <EditOpeningPage /> },
              { path: "openings/:openingId", element: <EditOpeningPage /> },
              { path: "openings/:openingId/questions", element: <QuestionsPage /> },
              { path: "openings/:openingId/candidates", element: <CandidatesPage /> },
              { path: "applications/:applicationId", element: <CandidatePage /> },
              { path: "applications/:applicationId/edit", element: <EditResumePage /> },
              { path: "skills", element: <SkillsPage /> },
              { path: "users", element: <UsersPage /> },
            ],
          },
        ],
      },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];
