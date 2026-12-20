import type { ReactNode } from "react";
import { ShieldCheck } from "lucide-react";

export default function AppHeader({ subtitle, children }: { subtitle: string; children?: ReactNode }) {
  return (
    <header className="sticky top-0 z-30 border-b border-border/70 bg-background/85 backdrop-blur">
      <div className="mx-auto flex h-16 w-full max-w-[1120px] items-center gap-3 px-5 sm:px-8">
        <a
          href="/"
          className="flex items-center gap-2.5 rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <span className="flex size-9 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
            <ShieldCheck className="size-5" aria-hidden="true" />
          </span>
          <span className="flex flex-col leading-tight">
            <span className="text-[15px] font-semibold tracking-tight">租安 LeaseGuard</span>
            <span className="hidden text-[11px] text-muted-foreground sm:block">{subtitle}</span>
          </span>
        </a>
        <div className="ml-auto flex items-center gap-2 text-sm sm:gap-4">{children}</div>
      </div>
    </header>
  );
}
