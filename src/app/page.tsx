import Nav from "@/components/Nav";
import MotionProvider from "@/components/MotionProvider";
import SmoothScroll from "@/components/SmoothScroll";
import SceneLoader from "@/components/SceneLoader";
import Hero from "@/components/Hero";
import Marquee from "@/components/Marquee";
import Story from "@/components/Story";
import Collections from "@/components/Collections";
import Shop from "@/components/Shop";
import Contact from "@/components/Contact";

export default function Page() {
  return (
    <MotionProvider>
    <SmoothScroll>
      <SceneLoader />
      <Nav />
      <main>
        <Hero />
        <Marquee />
        <Story />
        <Collections />
        <Shop />
        <Contact />
      </main>
    </SmoothScroll>
    </MotionProvider>
  );
}
