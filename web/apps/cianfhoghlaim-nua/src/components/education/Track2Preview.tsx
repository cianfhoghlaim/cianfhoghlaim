/**
 * Track 2 preview: Irish HTR. NOTHING here has run. Every metric is "pending" and the sample
 * is synthetic. The PREVIEW badge is mandatory (checked by the Bombadil LTL invariants).
 */
import * as React from "react";

type Stage = { id: string; title: string; detail: string };
type Track2 = {
  status?: string;
  headline?: string;
  note?: string;
  stages?: Stage[];
  synthetic_sample?: { label: string; diplomatic_seanchlo: string; caighdean: string };
  metrics?: Record<string, string>;
  next_week_plan?: { title: string; items: string[] };
};

import { IS_PUBLIC_DEMO_MODE } from "../CianfhoghlaimOS";

export function Track2Preview() {
  const [t2, setT2] = React.useState<Track2 | null>(null);

  React.useEffect(() => {
    const url = IS_PUBLIC_DEMO_MODE ? "/edge-snapshots/showcase.v1.json" : "/api/curriculum/track2/preview";
    fetch(url)
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => {
        if (!j || typeof j !== "object") {
          setT2(null);
          return;
        }
        const payload = IS_PUBLIC_DEMO_MODE ? (j as { track2_preview?: Track2 }).track2_preview : j;
        setT2((payload ?? null) as Track2 | null);
      })
      .catch(() => setT2(null));
  }, []);

  if (!t2 || !t2.stages) return null;

  return (
    <section className="space-y-3 rounded-xl border-2 border-dashed border-[var(--cf-gold)] bg-[var(--cf-gold-bg)] p-4" aria-labelledby="track2-h" data-track2-preview="true">
      <header className="space-y-1">
        <span className="inline-block rounded-full bg-amber-500 px-2.5 py-0.5 text-[11px] font-bold text-white">
          PREVIEW — NOT YET RUN
        </span>
        <h2 id="track2-h" className="text-xl font-bold tracking-tight">{t2.headline}</h2>
        <p className="max-w-3xl text-xs text-[var(--cf-text)]">{t2.note}</p>
      </header>

      <ol className="grid gap-2 md:grid-cols-5">
        {t2.stages.map((s, i) => (
          <li key={s.id} className="rounded-lg border border-[var(--cf-gold-border)] bg-[var(--cf-surface)] p-2 text-xs">
            <div className="text-[10px] font-bold text-[var(--cf-gold)]">STAGE {i + 1}</div>
            <div className="font-semibold">{s.title}</div>
            <p className="mt-0.5 text-[var(--cf-text-muted)]">{s.detail}</p>
          </li>
        ))}
      </ol>

      <div className="grid gap-3 lg:grid-cols-2">
        <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-3 text-xs">
          <div className="mb-1 text-[10px] font-bold uppercase text-[var(--cf-gold)]">{t2.synthetic_sample?.label}</div>
          <div className="text-[11px] text-[var(--cf-text-muted)]">Diplomatic (Seanchló)</div>
          <p className="font-serif text-base">{t2.synthetic_sample?.diplomatic_seanchlo}</p>
          <div className="mt-2 text-[11px] text-[var(--cf-text-muted)]">Standardised (Caighdeán Oifigiúil)</div>
          <p className="font-serif text-base">{t2.synthetic_sample?.caighdean}</p>
          <div className="mt-3 grid grid-cols-3 gap-2 text-center">
            {Object.entries(t2.metrics ?? {}).map(([k, v]) => (
              <div key={k} className="rounded border border-dashed border-[var(--cf-border)] py-1.5">
                <div className="text-sm font-bold text-[var(--cf-text-muted)]">{v}</div>
                <div className="text-[10px] uppercase text-[var(--cf-text-muted)]">{k.replace(/_/g, " ")}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-3 text-xs">
          <div className="mb-1 font-semibold">{t2.next_week_plan?.title}</div>
          <ul className="list-disc space-y-1 pl-4 text-[var(--cf-text)]">
            {t2.next_week_plan?.items.map((it, i) => <li key={i}>{it}</li>)}
          </ul>
          <p className="mt-2 text-[11px] text-[var(--cf-text-muted)]">This is a plan, not a result. It will be replaced by measured numbers after the run.</p>
        </div>
      </div>
    </section>
  );
}
