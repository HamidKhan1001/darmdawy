"use client";
import { useLocale } from "@/i18n/LocaleProvider";
import type { Category } from "@/data/products";
import { artFor } from "./Art";
import Reveal from "./Reveal";

export default function Collections() {
  const { t } = useLocale();
  const cats: Category[] = ["perfumes", "bukhoor", "skincare"];
  return (
    <section id="collections">
      <div className="container">
        <Reveal><span className="label">{t.collections.label}</span></Reveal>
        <Reveal delay={0.06}><h2>{t.collections.title}</h2></Reveal>
        <div className="grid3">
          {cats.map((c, i) => (
            <Reveal key={c} delay={i * 0.08}>
              <a href="#shop" className="collection">
                <div className="art">{artFor(c)}</div>
                <div>
                  <h3>{t.collections.items[c].title}</h3>
                  <p>{t.collections.items[c].body}</p>
                  <span className="more">{t.collections.shop} →</span>
                </div>
              </a>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
