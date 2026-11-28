"use client";
import { useLocale } from "@/i18n/LocaleProvider";

const Arrow = () => <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M5 12h14M13 6l6 6-6 6" /></svg>;

// Pure CSS entrance: the headline paints immediately and never waits for JavaScript.
export default function Hero() {
  const { t, locale } = useLocale();
  return (
    <section id="top" className="hero" key={locale}>
      <div className="container hero-grid">
        <div className="hero-text">
          <span className="label fade" style={{ ["--d" as string]: ".1s" }}>{t.hero.eyebrow}</span>
          <h1>
            {t.hero.title.map((line, i) => (
              <span className="line" key={i}><span style={{ ["--i" as string]: i }}>{line}</span></span>
            ))}
          </h1>
          <p className="lead fade" style={{ ["--d" as string]: ".55s" }}>{t.hero.sub}</p>
          <a href="#shop" className="btn fade" style={{ ["--d" as string]: ".7s" }}>{t.hero.cta}<Arrow /></a>
        </div>
        <div className="stage" data-stage="hero" aria-hidden />
      </div>
      <div className="scroll-hint"><i /> {t.hero.scroll}</div>
    </section>
  );
}
