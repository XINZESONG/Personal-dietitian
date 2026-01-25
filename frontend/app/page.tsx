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
          <p className="mt-1 text-muted-foreground">个人营养师 — 饮食记录与营养助手</p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button>开始使用</Button>
          <Button variant="outline">了解更多</Button>
        </div>

        <section>
          <h2 className="mb-2 text-sm font-medium text-muted-foreground">后端连接</h2>
          <ApiStatus />
        </section>
      </div>
    </main>
  );
}
