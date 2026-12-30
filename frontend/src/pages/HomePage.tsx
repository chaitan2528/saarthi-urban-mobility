import { useEffect, useRef } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import {
  AiAssistantSection,
  CtaSection,
  FeaturesSection,
  HeroSection,
  HowItWorksSection,
  InclusiveMobilitySection,
  QuickPlannerSection,
} from '../components/home'

gsap.registerPlugin(ScrollTrigger)

export function HomePage() {
  const pageRef = useRef<HTMLDivElement>(null)
  const originInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (
      typeof window === 'undefined' ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      return
    }

    const ctx = gsap.context(() => {
      const sections = gsap.utils.toArray<HTMLElement>('[data-reveal]')
      sections.forEach((section) => {
        gsap.from(section, {
          opacity: 0,
          y: 18,
          duration: 0.45,
          ease: 'power2.out',
          clearProps: 'opacity,transform',
          scrollTrigger: {
            trigger: section,
            start: 'top 88%',
            once: true,
          },
        })
      })
    }, pageRef)

    return () => ctx.revert()
  }, [])

  function handleFocusPlanner() {
    const plannerEl = document.getElementById('quick-planner')
    plannerEl?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    window.setTimeout(() => {
      originInputRef.current?.focus({ preventScroll: true })
    }, 280)
  }

  return (
    <div ref={pageRef} className="flex flex-col">
      <HeroSection onFocusPlanner={handleFocusPlanner} />
      <QuickPlannerSection originInputRef={originInputRef} />
      <HowItWorksSection />
      <FeaturesSection />
      <InclusiveMobilitySection />
      <AiAssistantSection />
      <CtaSection />
    </div>
  )
}
