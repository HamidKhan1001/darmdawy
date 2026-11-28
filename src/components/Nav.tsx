"use client";
import { useLocale } from "@/i18n/LocaleProvider";
import { Emblem } from "./Art";

export default function Nav() {
  const { t, toggle } = useLocale();
  return (
    <nav>
      <div className="container">
        <a href="#top" className="logo">
          <Emblem />
          <span>{t.brand}<small>{t.brandSub}</small></span>
        </a>
        <div className="links">
          <a href="#story">{t.nav.story}</a>
          <a href="#collections">{t.nav.collections}</a>
          <a href="#shop">{t.nav.shop}</a>
          <a href="#contact">{t.nav.contact}</a>
          <button className="pill keep" onClick={toggle} aria-label="Switch language">{t.nav.lang}</button>
        </div>
      </div>
    </nav>
  );
}
