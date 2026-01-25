import { ApiStatus } from "@/components/api-status";
import { Button } from "@/components/ui/button";

export default function Home() {
  return (
    <main className="min-h-screen p-6 md:p-10">
      <div className="mx-auto max-w-2xl space-y-8">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight md:text-3xl">
            Personal Dietitian
          </h1>
          <p className="mt-1 text-muted-foreground">Diet logging and nutrition assistant</p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button>Get started</Button>
          <Button variant="outline">Learn more</Button>
        </div>

        <section>
          <h2 className="mb-2 text-sm font-medium text-muted-foreground">Backend connection</h2>
          <ApiStatus />
        </section>
      </div>
    </main>
  );
}
