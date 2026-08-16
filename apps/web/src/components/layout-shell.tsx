import Link from "next/link";
import { Button } from "@/components/ui/button";

export function LayoutShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b sticky top-0 z-50 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container flex h-14 items-center px-4 md:px-8">
          <Link href="/" className="flex items-center space-x-2 font-bold text-primary">
            <span>AI Placement Arena</span>
          </Link>
          <div className="flex flex-1 items-center justify-end space-x-4">
            <nav className="hidden md:flex items-center space-x-4 text-sm font-medium">
              <Link href="/dashboard" className="transition-colors hover:text-foreground/80">Dashboard</Link>
              <Link href="/companies" className="transition-colors hover:text-foreground/80">Companies</Link>
              <Link href="/pricing" className="transition-colors hover:text-foreground/80">Pricing</Link>
            </nav>
            <div className="flex items-center space-x-2">
              <Link href="/login">
                <Button variant="ghost" size="sm">Log in</Button>
              </Link>
              <Link href="/signup">
                <Button size="sm">Sign up</Button>
              </Link>
            </div>
          </div>
        </div>
      </header>
      <main className="flex-1 flex flex-col">
        {children}
      </main>
    </div>
  );
}
