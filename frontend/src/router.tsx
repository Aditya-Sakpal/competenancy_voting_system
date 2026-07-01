import { createBrowserRouter } from "react-router-dom";

import { ProtectedRoute } from "@/components/common/ProtectedRoute";
import { AppLayout } from "@/components/layout/AppLayout";
import { AdminPage } from "@/pages/AdminPage";
import { AssessmentPage } from "@/pages/AssessmentPage";
import { AuthPage } from "@/pages/AuthPage";
import { InstructionsPage } from "@/pages/InstructionsPage";
import { LandingPage } from "@/pages/LandingPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { ResultsPage } from "@/pages/ResultsPage";
import { ReviewPage } from "@/pages/ReviewPage";

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { path: "/", element: <LandingPage /> },
      { path: "/auth", element: <AuthPage /> },
      {
        path: "/instructions",
        element: (
          <ProtectedRoute>
            <InstructionsPage />
          </ProtectedRoute>
        ),
      },
      {
        path: "/assessment",
        element: (
          <ProtectedRoute>
            <AssessmentPage />
          </ProtectedRoute>
        ),
      },
      {
        path: "/results",
        element: (
          <ProtectedRoute>
            <ResultsPage />
          </ProtectedRoute>
        ),
      },
      {
        path: "/review",
        element: (
          <ProtectedRoute>
            <ReviewPage />
          </ProtectedRoute>
        ),
      },
      {
        path: "/admin",
        element: (
          <ProtectedRoute requireAdmin>
            <AdminPage />
          </ProtectedRoute>
        ),
      },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
]);
