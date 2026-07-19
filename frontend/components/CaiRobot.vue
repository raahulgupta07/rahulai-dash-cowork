<!--
  CaiRobot — "Scout", the single CityAgent mascot.

  One face for the whole app. The visor is a tiny terminal screen (same dark tone
  as CaiTerminal) with one cyan eye that behaves per :state — it scans, carets,
  checks, sleeps. Replaces the 4 old ad-hoc robots (antenna mascot, dock bot, chat
  avatar) and the 🤖 emoji.

  Usage:
    <CaiRobot />                          idle, 44px
    <CaiRobot state="thinking" size="lg" />
    <CaiRobot :state="agentState" :size="28" />

  Props:
    state — idle | listening | thinking | searching | working | learning |
            loading | happy | done | warning | error | sleeping
    size  — number (px) OR keyword xs(26) sm(36) md(44) lg(72) xl(104)
-->
<template>
  <svg
    class="scout"
    :data-state="state"
    :width="px"
    :height="px"
    viewBox="0 0 48 48"
    fill="none"
    role="img"
    :aria-label="`Scout (${state})`"
  >
    <rect class="sh-ant" x="22.6" y="3.5" width="2.8" height="8" rx="1.4" />
    <circle class="sh-ring" cx="24" cy="3.4" r="2.6" />
    <circle class="sh-tip" cx="24" cy="3.4" r="2.6" />
    <rect class="sh-shell-dk" x="6" y="22" width="4.4" height="9" rx="2.2" />
    <rect class="sh-shell-dk" x="37.6" y="22" width="4.4" height="9" rx="2.2" />
    <rect class="sh-shell" x="9" y="11" width="30" height="27" rx="9" />
    <rect class="sh-glow" x="12.5" y="15.5" width="23" height="16" rx="6" />
    <rect class="sh-visor" x="13.5" y="16.5" width="21" height="14" rx="5" />
    <rect class="sh-pupil" x="20.5" y="21" width="7" height="4.4" rx="2.2" />
    <rect class="sh-scan" x="15.5" y="22.6" width="17" height="1.8" rx="0.9" />
    <rect class="sh-caret" x="29.5" y="20.5" width="2.4" height="5.4" rx="0.6" />
    <path class="sh-happy" d="M18.8 22.4c1.4 2.4 3.2 3.4 5.2 3.4s3.8-1 5.2-3.4" />
    <rect class="sh-bar b1" x="18.5" y="19.5" width="2.6" height="7" rx="1.3" />
    <rect class="sh-bar b2" x="22.7" y="19.5" width="2.6" height="7" rx="1.3" />
    <rect class="sh-bar b3" x="26.9" y="19.5" width="2.6" height="7" rx="1.3" />
    <circle class="sh-spin" cx="24" cy="23.4" r="4.6" />
    <path class="sh-check" d="M18.5 23.6l3.4 3.4 6.2-6.8" />
    <rect class="sh-z z1" x="30" y="17" width="3.4" height="1.5" rx="0.7" />
    <rect class="sh-z z2" x="30.6" y="16.4" width="2.6" height="1.5" rx="0.7" />
    <rect class="sh-z z3" x="31.2" y="15.8" width="2" height="1.5" rx="0.7" />
    <rect class="sh-chin" x="18" y="33.6" width="12" height="2.6" rx="1.3" />
  </svg>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{ state?: string; size?: number | string }>(), {
  state: 'idle',
  size: 44,
})

const SIZE_MAP: Record<string, number> = { xs: 26, sm: 36, md: 44, lg: 72, xl: 104 }
const px = computed(() => {
  const s = props.size
  if (typeof s === 'number') return s
  if (s in SIZE_MAP) return SIZE_MAP[s]
  const n = parseInt(String(s), 10)
  return Number.isFinite(n) ? n : 44
})
</script>

<style scoped>
/* palette — shared with CaiTerminal (screen #191510 + cyan eye) */
.scout { display: block; --cyan: #2BB6C8; --amber: #E0982E; --green: #46C77E; --red: #E0584B; }
.sh-shell { fill: #C2541E; } .sh-shell-dk { fill: #A8451A; } .sh-visor { fill: #191510; }
.sh-glow { fill: #241d15; } .sh-ant { fill: #C2541E; } .sh-chin { fill: #A8451A; }
.sh-tip { fill: var(--cyan); }
.sh-pupil { fill: var(--cyan); transform-box: fill-box; transform-origin: center; }
.sh-scan { fill: var(--cyan); opacity: 0; transform-box: fill-box; transform-origin: center; }
.sh-caret { fill: var(--cyan); opacity: 0; }
.sh-check { stroke: var(--green); stroke-width: 3.4; fill: none; stroke-linecap: round; stroke-linejoin: round; opacity: 0; }
.sh-ring { fill: none; stroke: var(--cyan); stroke-width: 1.6; opacity: 0; transform-box: fill-box; transform-origin: center; }
.sh-happy { stroke: var(--cyan); stroke-width: 2.6; fill: none; stroke-linecap: round; opacity: 0; }
.sh-bar { fill: var(--cyan); opacity: 0; transform-box: fill-box; transform-origin: bottom; }
.sh-spin { fill: none; stroke: var(--cyan); stroke-width: 2.6; stroke-linecap: round; opacity: 0; transform-box: fill-box; transform-origin: center; stroke-dasharray: 20 40; }
.sh-z { fill: var(--cyan); opacity: 0; }

@keyframes cair-ring { 0% { opacity: .5; transform: scale(.6) } 70% { opacity: 0; transform: scale(2.4) } 100% { opacity: 0; transform: scale(2.4) } }
@keyframes cair-blink { 0%, 90%, 100% { transform: scaleY(1) } 94% { transform: scaleY(.12) } }
@keyframes cair-scan { 0% { transform: translateX(-7px) } 50% { transform: translateX(7px) } 100% { transform: translateX(-7px) } }
@keyframes cair-caret { 50% { opacity: 0 } }
@keyframes cair-draw { 0% { stroke-dasharray: 0 40 } 100% { stroke-dasharray: 40 0 } }
@keyframes cair-dart { 0%, 100% { transform: translateX(-5px) } 25% { transform: translateX(5px) } 50% { transform: translateX(-3px) } 75% { transform: translateX(4px) } }
@keyframes cair-eq { 0%, 100% { transform: scaleY(.35) } 50% { transform: scaleY(1) } }
@keyframes cair-rot { to { transform: rotate(360deg) } }
@keyframes cair-up { 0% { transform: translateY(1px); opacity: 0 } 30% { opacity: .9 } 100% { transform: translateY(-6px); opacity: 0 } }
@keyframes cair-nod { 0%, 100% { transform: translateY(-1.5px) } 50% { transform: translateY(-3px) } }

.scout[data-state="idle"] .sh-pupil { animation: cair-blink 4.2s infinite; }
.scout[data-state="idle"] .sh-ring { animation: cair-ring 3.4s infinite; }
.scout[data-state="listening"] .sh-pupil { transform: scaleX(1.15); animation: cair-nod 2.2s ease-in-out infinite; }
.scout[data-state="listening"] .sh-ring { animation: cair-ring 1.9s infinite; }
.scout[data-state="thinking"] .sh-pupil { opacity: .25; }
.scout[data-state="thinking"] .sh-scan { opacity: .9; animation: cair-scan 1.5s ease-in-out infinite; }
.scout[data-state="thinking"] .sh-ring { animation: cair-ring 1.6s infinite; }
.scout[data-state="searching"] .sh-pupil { transform: scaleX(.7); animation: cair-dart 1.1s ease-in-out infinite; }
.scout[data-state="searching"] .sh-ring { animation: cair-ring 1.5s infinite; }
.scout[data-state="working"] .sh-pupil { transform: translateX(-4px); }
.scout[data-state="working"] .sh-caret { opacity: 1; animation: cair-caret 1s steps(1) infinite; }
.scout[data-state="working"] .sh-ring { animation: cair-ring 1.1s infinite; }
.scout[data-state="learning"] .sh-pupil { opacity: 0; }
.scout[data-state="learning"] .sh-bar { opacity: 1; animation: cair-eq 1s ease-in-out infinite; }
.scout[data-state="learning"] .sh-bar.b2 { animation-delay: .18s; }
.scout[data-state="learning"] .sh-bar.b3 { animation-delay: .36s; }
.scout[data-state="learning"] .sh-ring { animation: cair-ring 1.3s infinite; }
.scout[data-state="loading"] .sh-pupil { opacity: 0; }
.scout[data-state="loading"] .sh-spin { opacity: 1; animation: cair-rot .9s linear infinite; }
.scout[data-state="happy"] .sh-pupil { opacity: 0; }
.scout[data-state="happy"] .sh-happy { opacity: 1; }
.scout[data-state="happy"] .sh-ring { animation: cair-ring 2s infinite; }
.scout[data-state="done"] .sh-pupil { opacity: 0; }
.scout[data-state="done"] .sh-check { opacity: 1; animation: cair-draw .5s ease-out; }
.scout[data-state="warning"] .sh-visor { fill: #2a2110; }
.scout[data-state="warning"] .sh-pupil { fill: var(--amber); transform: scaleX(.55) scaleY(1.1); animation: cair-blink 1.4s infinite; }
.scout[data-state="warning"] .sh-ring { stroke: var(--amber); animation: cair-ring 1.4s infinite; }
.scout[data-state="warning"] .sh-tip { fill: var(--amber); }
.scout[data-state="error"] .sh-visor { fill: #2a1512; }
.scout[data-state="error"] .sh-pupil { fill: var(--red); transform: scaleY(.35); }
.scout[data-state="error"] .sh-tip { fill: var(--red); }
.scout[data-state="sleeping"] .sh-pupil { transform: scaleY(.12); opacity: .6; }
.scout[data-state="sleeping"] .sh-z { opacity: 1; animation: cair-up 2.4s ease-out infinite; }
.scout[data-state="sleeping"] .sh-z.z2 { animation-delay: .8s; }
.scout[data-state="sleeping"] .sh-z.z3 { animation-delay: 1.6s; }

@media (prefers-reduced-motion: reduce) {
  .scout * { animation: none !important; }
  .scout[data-state="thinking"] .sh-scan,
  .scout[data-state="learning"] .sh-bar,
  .scout[data-state="loading"] .sh-spin,
  .scout[data-state="sleeping"] .sh-z { opacity: .9; }
}
</style>
