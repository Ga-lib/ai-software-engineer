export function NavBar() {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-border/60 bg-background/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
        <div className="flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-primary" />
          <span className="font-mono text-sm font-medium tracking-tight">
            agent.engineer
          </span>
        </div>

        <nav className="hidden items-center gap-8 text-sm text-muted md:flex">
          <a href="#pipeline" className="transition-colors hover:text-foreground">
            Pipeline
          </a>
          <a href="#docs" className="transition-colors hover:text-foreground">
            Docs
          </a>
          <a
            href="/dashboard"
            className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-opacity hover:opacity-90"
          >
            Open Dashboard
          </a>
        </nav>
      </div>
    </header>
  );
}