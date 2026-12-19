import { NavBar } from "@/components/nav-bar";
import { AgentPipeline } from "@/components/agent-pipeline";

export default function Home() {
  return (
    <div className="min-h-screen bg-background">
      <NavBar />

      <main className="mx-auto max-w-6xl px-6">
        <section className="flex flex-col items-center pb-24 pt-24 text-center md:pt-32">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-xs text-muted">
            <span className="h-1.5 w-1.5 rounded-full bg-secondary" />
            Six agents. One pipeline. Zero babysitting.
          </div>

          <h1 className="max-w-3xl text-balance text-4xl font-medium tracking-tight text-foreground md:text-6xl">
            Describe the software.
            <br />
            <span className="text-muted">The agents build it.</span>
          </h1>

          <p className="mt-6 max-w-xl text-balance text-base text-muted md:text-lg">
            Submit one request. Watch a Planner, Researcher, Coder, Reviewer, Tester,
            and Technical Writer collaborate in real time to deliver working, tested,
            documented code.
          </p>

          <div className="mt-10 flex flex-col gap-3 sm:flex-row">
            <a
              href="/dashboard"
              className="rounded-md bg-primary px-6 py-3 text-sm font-medium text-primary-foreground transition-opacity hover:opacity-90"
            >
              Open Dashboard
            </a>

            <a
              href="#pipeline"
              className="rounded-md border border-border px-6 py-3 text-sm font-medium text-foreground transition-colors hover:bg-surface"
            >
              See how it works
            </a>
          </div>
        </section>

        <section id="pipeline" className="pb-32">
          <div className="mb-12 text-center">
            <p className="font-mono text-xs uppercase tracking-widest text-secondary">
              The pipeline
            </p>
            <h2 className="mt-3 text-2xl font-medium tracking-tight text-foreground md:text-3xl">
              Every request passes through six specialists
            </h2>
          </div>

          <AgentPipeline />
        </section>
      </main>
    </div>
  );
}