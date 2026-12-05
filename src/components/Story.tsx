"use client";
import { useLocale } from "@/i18n/LocaleProvider";
import Reveal from "./Reveal";

export default function Story() {
  const { t } = useLocale();
  return (
    <section id="story" className="story">
      <div className="container story-grid">
      <div>
        <Reveal><span className="label">{t.story.label}</span></Reveal>
        <Reveal delay={0.08}><h2>{t.story.title}</h2></Reveal>
        <Reveal delay={0.12}><div className="divider"><i /></div></Reveal>
        <Reveal delay={0.2}><p className="lead">{t.story.body}</p></Reveal>
      </div>
      <div className="story-stage" data-stage="story" aria-hidden />
      </div>
    </section>
  );
}
