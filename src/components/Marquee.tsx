"use client";
import { useLocale } from "@/i18n/LocaleProvider";

// Slow, constant-speed ticker. Pure CSS, so it never competes with scrolling.
export default function Marquee() {
  const { t } = useLocale();
  return (
    <div className="marquee" aria-hidden>
      <div className="marquee-track">
        {Array.from({ length: 12 }).map((_, i) => <span key={i}>{t.marquee}</span>)}
      </div>
    </div>
  );
}
