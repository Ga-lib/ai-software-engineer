const AGENTS = [
  { name: "Planner", detail: "Breaks the request into subtasks" },
  { name: "Research", detail: "Gathers technical context" },
  { name: "Coding", detail: "Writes the implementation" },
  { name: "Reviewer", detail: "Finds bugs and edge cases" },
  { name: "Tester", detail: "Writes and validates tests" },
  { name: "Documentation", detail: "Writes developer docs" },
];

export function AgentPipeline() {
  return (
    <div className="relative mx-auto w-full max-w-4xl">
      <div className="grid grid-cols-1 gap-3 md:grid-cols-6 md:gap-0">
        {AGENTS.map((agent, i) => (
          <div key={agent.name} className="relative flex items-center">
            {/* connector line to next node (desktop only) */}
            {i < AGENTS.length - 1 && (
              <div className="absolute left-1/2 top-1/2 hidden h-px w-full -translate-y-1/2 bg-border md:block" />
            )}

            <div className="relative z-10 flex w-full flex-col items-center gap-3 rounded-xl border border-border bg-surface px-4 py-6 text-center">
              <div className="flex h-9 w-9 items-center justify-center rounded-full border border-primary/40 bg-primary/10 font-mono text-xs text-primary">
                {String(i + 1).padStart(2, "0")}
              </div>
              <div>
                <p className="text-sm font-medium text-foreground">{agent.name}</p>
                <p className="mt-1 text-xs leading-snug text-muted">{agent.detail}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}