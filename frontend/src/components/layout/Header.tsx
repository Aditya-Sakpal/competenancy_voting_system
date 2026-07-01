import { LogOut, ShieldCheck, Vote } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import { ThemeToggle } from "@/components/layout/ThemeToggle";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";

/** Top navigation bar. */
export function Header() {
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/");
  }

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-background/80 backdrop-blur-md">
      <div className="container flex h-16 items-center justify-between">
        <Link to="/" className="flex items-center gap-2 font-semibold focus-ring rounded-md">
          <span className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <Vote className="size-5" />
          </span>
          <span className="hidden sm:inline">Civic Competency Assessment</span>
          <span className="sm:hidden">CCA</span>
        </Link>

        <nav className="flex items-center gap-1.5">
          {user?.role === "admin" && (
            <Button variant="ghost" size="sm" onClick={() => navigate("/admin")}>
              <ShieldCheck className="size-4" /> Admin
            </Button>
          )}
          <ThemeToggle />
          {isAuthenticated ? (
            <Button variant="outline" size="sm" onClick={handleLogout}>
              <LogOut /> Sign out
            </Button>
          ) : (
            <Button size="sm" onClick={() => navigate("/auth")}>
              Sign in
            </Button>
          )}
        </nav>
      </div>
    </header>
  );
}
