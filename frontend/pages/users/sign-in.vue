<template>
  <div v-if="pageLoaded" class="cai-root">

    <!-- ============ top brand bar ============ -->
    <header class="cai-header">
      <div style="display:flex; align-items:center; gap:12px;">
        <img src="/assets/logo-mark.png" alt="City Agent Insights" style="width:40px; height:40px; object-fit:contain; display:block;" />
        <div style="line-height:1.1;">
          <div style="font-size:16px; font-weight:600; letter-spacing:-.01em;">City Agent <span style="color:#C2541E;">Insights</span></div>
          <div style="font-size:9.5px; letter-spacing:.22em; color:#9A8F80; font-weight:600; margin-top:2px;">DATA INTELLIGENCE</div>
        </div>
      </div>
      <div style="display:flex; align-items:center; gap:7px; padding:6px 12px 6px 10px; border:1px solid #E6DCCE; border-radius:999px; background:#FBFBFC; font-size:12px; color:#5C534A;">
        <span style="width:7px; height:7px; border-radius:50%; background:#3FA86B; box-shadow:0 0 0 3px rgba(63,168,107,.18);"></span>
        <span style="font-weight:600;">v{{ hybridVersion }} · {{ envLabel }}</span>
      </div>
    </header>

    <!-- ============ body ============ -->
    <main class="cai-main">

      <!-- LEFT: sign in -->
      <div class="cai-left">
        <section style="max-width:470px; width:100%;">

          <!-- first-run badge (only when no users exist yet) -->
          <div v-if="needsSetup" style="display:inline-flex; align-items:center; gap:7px; margin-bottom:14px; padding:5px 12px 5px 9px; border:1px solid #E6DCCE; border-radius:999px; background:#FBFBFC; font-size:11.5px; font-weight:600; letter-spacing:.04em; color:#8A7F70;">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none"><path d="M12 2l8 4v6c0 5-3.5 8-8 10-4.5-2-8-5-8-10V6l8-4z" stroke="#A8330F" stroke-width="1.8" stroke-linejoin="round"/><path d="M9 12l2 2 4-4" stroke="#A8330F" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
            FIRST-RUN SETUP
          </div>

          <h1 v-if="needsSetup" class="cai-h1">
            Welcome,<br>create your <span style="font-style:italic; color:#A8330F;">super-admin</span>
          </h1>
          <h1 v-else class="cai-h1">
            {{ greeting }},<br>sign in to <span style="font-style:italic; color:#A8330F;">City Agent Insights</span>
          </h1>
          <p v-if="needsSetup" style="margin:0 0 22px; font-size:15px; line-height:1.5; color:#6E6356; max-width:400px;">
            This is the first account on this server — it becomes the owner. Sign-up locks automatically once it's created.
          </p>
          <p v-else style="margin:0 0 22px; font-size:15px; line-height:1.5; color:#6E6356; max-width:390px;">
            Your data intelligence — answered with the source query, every time.
          </p>

          <p v-if="error_message" v-html="error_message" style="margin:0 0 16px; color:#C2410C; font-size:13.5px; white-space:pre-line;"></p>

          <!-- LDAP mode banner: the email form is now a directory sign-in -->
          <div v-if="ldapMode" class="cai-ldap-note">
            <span style="display:inline-flex; align-items:center; gap:7px;">
              <span style="width:16px;height:16px;display:inline-flex" v-html="idpLogoSvg(ldapLogo)"></span>
              Signing in to {{ ldapDirName }}
            </span>
            <button type="button" @click="exitLdap" class="cai-back">← Other options</button>
          </div>

          <!-- form -->
          <form v-if="showForm" @submit.prevent="needsSetup ? createAdmin() : signInWithCredentials()" style="display:flex; flex-direction:column; gap:10px;">
            <label v-if="needsSetup" class="cai-field" style="display:flex; flex-direction:column; gap:3px; background:#FFFFFF; border:1px solid #E4D9CA; border-radius:12px; padding:9px 15px;">
              <span style="font-size:11px; font-weight:600; letter-spacing:.03em; color:#9A8F80;">FULL NAME</span>
              <input id="adminName" type="text" v-model="adminName" placeholder="Admin" autocomplete="name"
                style="border:none; outline:none; background:transparent; font-family:inherit; font-size:15px; color:#1A1611; padding:1px 0;" />
            </label>
            <label class="cai-field" style="display:flex; flex-direction:column; gap:3px; background:#FFFFFF; border:1px solid #E4D9CA; border-radius:12px; padding:9px 15px;">
              <span style="font-size:11px; font-weight:600; letter-spacing:.03em; color:#9A8F80;">{{ ldapMode ? 'USERNAME' : 'EMAIL' }}</span>
              <input id="email" :type="ldapMode ? 'text' : 'email'" v-model="email" :placeholder="ldapMode ? 'jdoe' : 'you@company.com'" :autocomplete="needsSetup ? 'email' : 'username'"
                style="border:none; outline:none; background:transparent; font-family:inherit; font-size:15px; color:#1A1611; padding:1px 0;" />
            </label>

            <label class="cai-field" style="position:relative; display:flex; flex-direction:column; gap:3px; background:#FFFFFF; border:1px solid #E4D9CA; border-radius:12px; padding:9px 15px;">
              <span style="font-size:11px; font-weight:600; letter-spacing:.03em; color:#9A8F80;">PASSWORD</span>
              <input id="password" :type="showPw ? 'text' : 'password'" v-model="password" placeholder="••••••••••" :autocomplete="needsSetup ? 'new-password' : 'current-password'"
                style="border:none; outline:none; background:transparent; font-family:inherit; font-size:15px; color:#1A1611; padding:1px 50px 1px 0;" />
              <button type="button" @click="showPw = !showPw"
                style="position:absolute; right:13px; top:50%; transform:translateY(-50%); border:none; background:#EEF0F3; color:#8A7F70; font-family:inherit; font-size:12px; font-weight:600; padding:5px 11px; border-radius:8px; cursor:pointer;">{{ showPw ? 'Hide' : 'Show' }}</button>
            </label>

            <!-- password hint (setup only) -->
            <div v-if="needsSetup" style="display:flex; gap:14px; padding:1px 2px 4px; font-size:12.5px; color:#7A7064;">
              <span style="display:inline-flex; align-items:center; gap:5px;"><span style="color:#3FA86B;">✓</span> 8+ characters</span>
              <span style="display:inline-flex; align-items:center; gap:5px;"><span style="color:#3FA86B;">✓</span> any character allowed</span>
            </div>

            <div v-if="!needsSetup" style="display:flex; align-items:center; justify-content:space-between; padding:1px 2px 3px;">
              <button type="button" @click="rememberMe = !rememberMe" style="display:flex; align-items:center; gap:9px; border:none; background:none; cursor:pointer; font-family:inherit; padding:0;">
                <span style="width:18px; height:18px; border-radius:6px; display:flex; align-items:center; justify-content:center; transition:.15s;"
                  :style="{ background: rememberMe ? '#C2541E' : '#FFFFFF', border: '1.5px solid ' + (rememberMe ? '#C2541E' : '#CFC4B4') }">
                  <svg v-if="rememberMe" width="11" height="11" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.2l2.2 2.3L9.5 3.5" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
                </span>
                <span style="font-size:13.5px; color:#5C534A;">Remember me</span>
              </button>
              <NuxtLink v-if="smtpEnabled" to="/users/forgot-password" class="cai-link" style="font-size:13.5px; color:#8A7F70; text-decoration:none; font-weight:500;">{{ $t('auth.forgotPassword') }}</NuxtLink>
            </div>

            <button type="submit" :disabled="isSubmitting" class="btn clay">
              <template v-if="isSubmitting"><Spinner class="h-5 w-5" />{{ needsSetup ? 'Creating admin…' : $t('auth.loggingIn') }}</template>
              <template v-else>
                {{ needsSetup ? 'Create admin & sign in' : (ldapMode ? ('Sign in to ' + ldapDirName) : 'Continue with email') }}
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none"><path d="M5 12h13M13 6l6 6-6 6" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>
              </template>
            </button>
          </form>

          <!-- setup-only: lock note + pointer to Settings for the LLM key -->
          <template v-if="needsSetup">
            <p style="margin:16px 0 0; font-size:12.5px; color:#A89C8C; display:flex; align-items:center; gap:7px;">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none"><rect x="5" y="11" width="14" height="9" rx="2" stroke="#A89C8C" stroke-width="1.8"/><path d="M8 11V8a4 4 0 0 1 8 0v3" stroke="#A89C8C" stroke-width="1.8"/></svg>
              This screen appears only once — registration closes after this account.
            </p>
            <div style="margin-top:14px; display:flex; align-items:flex-start; gap:10px; padding:11px 14px; background:#FBF7F1; border:1px solid #ECE3D5; border-radius:13px;">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" style="flex-shrink:0; margin-top:1px;"><circle cx="12" cy="12" r="9" stroke="#A8330F" stroke-width="1.8"/><path d="M12 8h.01M11 12h1v4h1" stroke="#A8330F" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
              <span style="font-size:12.5px; line-height:1.45; color:#7A7064;">After sign-in, add your <strong style="color:#5C534A;">OpenRouter key</strong> in <strong style="color:#5C534A;">Settings → Models</strong> to power answers.</span>
            </div>
          </template>

          <!-- divider (only if at least one provider is enabled, and not in LDAP mode) -->
          <div v-if="showProviders && !needsSetup && !ldapMode" style="display:flex; align-items:center; gap:14px; margin:16px 0 12px;">
            <span style="flex:1; height:1px; background:#E6DCCE;"></span>
            <span style="font-size:11.5px; font-weight:600; letter-spacing:.06em; color:#A89C8C;">OR CONTINUE WITH</span>
            <span style="flex:1; height:1px; background:#E6DCCE;"></span>
          </div>

          <!-- unified provider stack: Google → any configured OIDC provider → LDAP directory buttons.
               One consistent full-width .btn for every provider (no more three clashing button tiers). -->
          <div v-if="showProviders && !needsSetup && !ldapMode" class="cai-btn-stack">
            <!-- Google (its own OAuth flow) -->
            <button v-if="showGoogle" type="button" class="btn" @click="signInWithGoogle" :disabled="loadingProvider !== null">
              <Spinner v-if="loadingProvider === 'google'" class="h-4 w-4" />
              <span v-else class="btn-ico" v-html="idpLogoSvg(googleLogo)"></span>
              Continue with Google
            </button>

            <!-- One button per enabled OIDC provider (Microsoft, Keycloak, Okta, 2nd OIDC, …) -->
            <button v-for="p in oidcProviders" :key="p.name" type="button"
              :class="['btn', isPlainProvider(p) ? '' : 'tinted']"
              @click="signInWithProvider(p.name)" :disabled="loadingProvider !== null">
              <Spinner v-if="loadingProvider === p.name" class="h-4 w-4" />
              <span v-else class="btn-ico" v-html="idpLogoSvg(p.logo || providerBrand(p))"></span>
              Continue with {{ p.label || p.name }}
            </button>

            <!-- One button per enabled LDAP directory (fallback: a single generic LDAP button) -->
            <template v-if="showLdap">
              <button v-for="d in ldapButtons" :key="d.id" type="button" class="btn tinted" @click="enterLdap(d)">
                <span class="btn-ico" v-html="idpLogoSvg(ldapLogo)"></span>
                Continue with {{ d.name }}
              </button>
            </template>
          </div>
        </section>
      </div>

      <!-- RIGHT: cinematic launch hero (AuthShowcase owns the whole panel) -->
      <section class="cai-right" style="position:relative; align-self:stretch; min-height:0; border-radius:24px; overflow:hidden; box-shadow:0 40px 90px -40px rgba(40,24,12,.7); border:1px solid rgba(214,112,55,.16);">
        <AuthShowcase />
      </section>
      </main>

    <footer style="text-align:center; padding:8px 0 12px; font-size:12.5px; color:#A89C8C; flex-shrink:0;">© 2026 City Agent Insights · Data Intelligence &amp; Analytics</footer>
  </div>
  <div v-else class="flex h-screen items-center justify-center" style="background:#F5F6F8"><Spinner class="h-6 w-6" /></div>
</template>


<script setup lang="ts">
import AuthShowcase from '~/components/auth/AuthShowcase.vue'

import qs from 'qs';

import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue';
import Spinner from '~/components/Spinner.vue';
import { idpLogoSvg } from '~/utils/idpLogos';

const { t } = useI18n()
const { rawToken } = useAuthState()
const { fetchOrganization } = useOrganization()
const route = useRoute()
const googleSignIn = ref(false)
const googleLogo = ref('google')
const signupEnabled = ref(false)
// First-run: server has zero users -> show the create-super-admin form instead
// of login. Flips to false forever once the first account exists. Fail-closed.
const needsSetup = ref(false)
const adminName = ref('Admin')
const oidcProviders = ref<{ name: string; enabled: boolean; logo?: string; label?: string }[]>([])
const loadingProvider = ref<string | null>(null)
const authMode = ref<'hybrid'|'local_only'|'sso_only'>('hybrid')
const smtpEnabled = ref(false)
const ldapEnabled = ref(false)
const ldapLogo = ref('ldap')
// Enabled LDAP/AD directories from GET /api/settings (ldap_directories). Each real
// directory becomes its own button; LDAP auth runs through the local login endpoint.
const ldapDirectories = ref<{ id: string; name: string }[]>([])
// LDAP mode = the email form collects directory username+password, submitted to the
// same /api/auth/jwt/login endpoint (the backend performs the LDAP bind there).
const ldapMode = ref(false)
const ldapDirName = ref('LDAP')

// Which auth providers the admin has enabled (Settings → Identity Provider).
// oidcProviders is already filtered to enabled-only on load — render one button each
// (so Okta / a 2nd generic OIDC get their own button, not just 3 hardcoded slots).
const showGoogle = computed(() => googleSignIn.value)
const showLdap = computed(() => ldapEnabled.value)
// One LDAP button per enabled directory; if none are configured but LDAP is on,
// fall back to a single generic "Continue with LDAP" button.
const ldapButtons = computed(() =>
  ldapDirectories.value.length
    ? ldapDirectories.value
    : [{ id: '__ldap__', name: 'LDAP' }]
)
const showProviders = computed(() => showGoogle.value || oidcProviders.value.length > 0 || showLdap.value)
// Pick a brand logo key for an OIDC provider: admin's custom logo wins, else infer
// a brand from the provider name (idpLogoSvg falls back to the generic OIDC mark).
function providerBrand(p: { name?: string }): string {
  const n = (p.name || '').toLowerCase()
  if (/microsoft|azure|entra/.test(n)) return 'microsoft'
  if (/keycloak/.test(n)) return 'keycloak'
  if (/okta/.test(n)) return 'okta'
  if (/google/.test(n)) return 'google'
  if (/auth0/.test(n)) return 'auth0'
  if (/onelogin/.test(n)) return 'onelogin'
  if (/ping/.test(n)) return 'ping'
  if (/jumpcloud/.test(n)) return 'jumpcloud'
  if (/adfs|federation/.test(n)) return 'adfs'
  if (/saml/.test(n)) return 'saml'
  return 'oidc'
}
// Microsoft/Google read as "plain" buttons; other SSO/enterprise get the tinted wash.
const isPlainProvider = (p: { name?: string }) => /microsoft|azure|entra|google/i.test(p.name || '')
const isSubmitting = ref(false)
const rememberMe = ref(true)
const revealForm = ref(false)
const localOverride = computed(() => route.query.local === 'true')
// Form is shown unless the deployment is SSO-only (then it's revealed via Admin/LDAP).
// First-run setup always forces the form (must be able to create the admin).
const showForm = computed(() => needsSetup.value || authMode.value !== 'sso_only' || localOverride.value || revealForm.value)

// Load the design fonts (Spectral serif heading + Hanken Grotesk body) for this page.
useHead({
  link: [
    { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
    { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
    { rel: 'stylesheet', href: 'https://fonts.googleapis.com/css2?family=Spectral:ital,wght@0,400;0,500;0,600;1,400&family=Hanken+Grotesk:wght@400;500;600;700&display=swap' },
  ],
})

// Version chip: real product version (VERSION_HYBRID) from /api/settings,
// with an env label derived from the host (localhost -> local, else prod).
const hybridVersion = ref('…')
const envLabel = computed(() => {
  if (import.meta.client) {
    const h = window.location.hostname
    if (h === 'localhost' || h === '127.0.0.1') return 'local'
  }
  return 'prod'
})

// Time-of-day greeting (client-only page, so local hour is correct).
const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 5) return 'Working late'
  if (h < 12) return 'Good morning'
  if (h < 17) return 'Good afternoon'
  if (h < 22) return 'Good evening'
  return 'Working late'
})

definePageMeta({
  auth: {
    unauthenticatedOnly: true,
  },
  layout: 'users'
})

// Define reactive references for email and password
const email = ref('');
const password = ref('');
const showPw = ref(false);

const error_message = ref('')
// Extract the signIn function from useAuth
const { signIn, getSession } = useAuth();

// ===================== right-panel "agent at work" showcase =====================
// Each turn mirrors the REAL end-to-end app flow: connect a real connector type →
// Auto model routing → plan + run SQL → answer + Decision → build dashboard →
// build slide deck → schedule + email. Connector names are real catalog types
// (data_source_registry.py). Kept snappy so the whole loop stays tight.
const turns = [
  {
    q: 'Top 5 artists by revenue this quarter?',
    sources: [
      { name: 'Postgres', sub: 'primary db' },
      { name: 'Snowflake', sub: 'warehouse' },
      { name: 'BigQuery', sub: 'analytics' },
      { name: 'SharePoint', sub: 'files' },
    ],
    pick: 0,
    model: { tier: 'Balanced', name: 'claude-sonnet' },
    tasks: ['Scan invoice_line · 4.2M rows', 'Join track ⋈ artist', 'Aggregate revenue', 'Rank top 5'],
    a: 'Rock leads with +$11.2K this quarter.', delta: '+12% QoQ',
    decision: { tone: 'Act', text: 'Lean budget into the Rock catalog before Q-end.' },
    chart: [52, 68, 44, 90, 76],
    kpis: [{ label: 'Revenue', val: '$92.4K' }, { label: 'Top genre', val: 'Rock' }, { label: 'QoQ', val: '+12%' }],
    slides: ['Revenue', 'Top 5', 'Next steps'],
  },
  {
    q: 'Which customers churned in May?',
    sources: [
      { name: 'MySQL', sub: 'app db' },
      { name: 'Redshift', sub: 'warehouse' },
      { name: 'MongoDB', sub: 'events' },
      { name: 'Databricks', sub: 'lakehouse' },
    ],
    pick: 1,
    model: { tier: 'Fast', name: 'claude-haiku' },
    tasks: ['Load subscriptions', 'Flag lapsed accounts', 'Compute lost MRR', 'Group by plan'],
    a: '23 accounts lapsed → −$4.8K MRR.', delta: '−4.8K MRR',
    decision: { tone: 'Watch', text: 'Pro plan drove 70% of churn — trigger a win-back.' },
    chart: [80, 72, 58, 46, 30],
    kpis: [{ label: 'Churned', val: '23' }, { label: 'Lost MRR', val: '−$4.8K' }, { label: 'Worst plan', val: 'Pro' }],
    slides: ['Churn', 'By plan', 'Win-back'],
  },
  {
    q: "Forecast next month's signups.",
    sources: [
      { name: 'BigQuery', sub: 'analytics' },
      { name: 'ClickHouse', sub: 'events' },
      { name: 'MS Fabric', sub: 'lakehouse' },
      { name: 'Power BI', sub: 'datasets' },
    ],
    pick: 2,
    model: { tier: 'Reason', name: 'claude-opus' },
    tasks: ['Read events.signup', 'Build 12-month series', 'Fit trend model', 'Project next period'],
    a: '≈ 1,420 signups expected, up 9%.', delta: '+9% MoM',
    decision: { tone: 'Plan', text: 'Staff support for ~130 extra signups next month.' },
    chart: [40, 55, 50, 70, 82, 95],
    kpis: [{ label: 'Forecast', val: '1,420' }, { label: 'MoM', val: '+9%' }, { label: 'Confidence', val: '±6%' }],
    slides: ['Trend', 'Forecast', 'Capacity'],
  },
]

const scene = ref(1)
const activeSources = ref<{ name: string; sub: string }[]>([])
const pickedSource = ref<number | null>(null)
const connecting = ref(false)
const question = ref('')
const showQuestion = ref(false)
const showModel = ref(false)
const modelPick = ref<{ tier: string; name: string }>({ tier: '', name: '' })
const tasks = ref<{ label: string; status: string }[]>([])
const chart = ref<number[]>([])
const chartGrown = ref(false)
const resultText = ref('')
const streaming = ref(false)
const delta = ref('')
const decision = ref<{ tone?: string; text?: string }>({})
const kpis = ref<{ label: string; val: string }[]>([])
const slides = ref<string[]>([])

let mounted = true
let timers: ReturnType<typeof setTimeout>[] = []
const wait = (ms: number) => new Promise<void>(r => { const tm = setTimeout(r, ms); timers.push(tm) })

const sourceTiles = computed(() => activeSources.value.map((src, idx) => {
  const picked = idx === pickedSource.value
  return {
    name: src.name, sub: src.sub, picked,
    bd: picked ? '#D67037' : 'rgba(255,255,255,.08)',
    bg: picked ? 'rgba(214,112,55,.12)' : 'rgba(255,255,255,.03)',
    nameColor: picked ? '#F1E6DB' : '#CABBAC',
  }
}))
const taskRows = computed(() => tasks.value.map(t => ({
  label: t.label,
  done: t.status === 'done', active: t.status === 'active', pending: t.status === 'pending',
  color: t.status === 'done' ? '#8A7868' : (t.status === 'active' ? '#F1E6DB' : '#9aa0aa'),
  deco: t.status === 'done' ? 'line-through' : 'none',
})))
const progressCount = computed(() => tasks.value.filter(t => t.status === 'done').length + ' / ' + tasks.value.length)
const chartBars = computed(() => (chart.value || []).map((h, idx) => ({
  h: chartGrown.value ? h + '%' : '0%',
  delay: (idx * 0.06) + 's',
})))
const connectName = computed(() => pickedSource.value != null && activeSources.value[pickedSource.value] ? activeSources.value[pickedSource.value].name : '')
const statusLine = computed(() => {
  switch (scene.value) {
    case 1: return 'live · connecting to your data'
    case 2: return 'live · running the query'
    case 3: return 'live · answered from your data'
    case 4: return 'live · building your dashboard'
    case 5: return 'live · generating the slide deck'
    default: return 'live · scheduled & emailed'
  }
})

async function runShowcase(i: number) {
  if (!mounted) return
  const turn = turns[i % turns.length]

  // SCENE 1 — pick a real connector
  scene.value = 1; activeSources.value = turn.sources; pickedSource.value = null; connecting.value = false
  question.value = turn.q; showQuestion.value = false; showModel.value = false
  tasks.value = []; chart.value = turn.chart; chartGrown.value = false
  resultText.value = ''; streaming.value = false; delta.value = ''
  decision.value = {}; kpis.value = []; slides.value = []
  await wait(750); if (!mounted) return
  pickedSource.value = turn.pick
  await wait(700); if (!mounted) return
  connecting.value = true
  await wait(750); if (!mounted) return

  // SCENE 2 — ask + Auto model routing + plan/run SQL checklist
  tasks.value = turn.tasks.map((label, idx) => ({ label, status: idx === 0 ? 'active' : 'pending' }))
  scene.value = 2; showQuestion.value = true
  await wait(380); if (!mounted) return
  modelPick.value = turn.model; showModel.value = true   // Auto → tier · model
  await wait(560)
  for (let k = 0; k < turn.tasks.length; k++) {
    if (!mounted) return
    tasks.value = tasks.value.map((x, idx) =>
      idx <= k ? { ...x, status: 'done' } : (idx === k + 1 ? { ...x, status: 'active' } : x))
    await wait(560)
  }
  await wait(380); if (!mounted) return

  // SCENE 3 — answer (streamed) + Decision
  scene.value = 3; resultText.value = ''; streaming.value = true; chartGrown.value = false
  await wait(120); if (!mounted) return
  chartGrown.value = true
  await wait(320)
  for (let c = 1; c <= turn.a.length; c++) {
    if (!mounted) return
    resultText.value = turn.a.slice(0, c)
    await wait(20)
  }
  if (!mounted) return
  streaming.value = false; delta.value = turn.delta
  await wait(550); if (!mounted) return
  decision.value = turn.decision   // So-what callout
  await wait(2300); if (!mounted) return

  // SCENE 4 — build dashboard (KPI tiles + chart)
  scene.value = 4; kpis.value = turn.kpis; chartGrown.value = false
  await wait(160); if (!mounted) return
  chartGrown.value = true
  await wait(2300); if (!mounted) return

  // SCENE 5 — generate slide deck
  scene.value = 5; slides.value = turn.slides
  await wait(2100); if (!mounted) return

  // SCENE 6 — schedule + email
  scene.value = 6
  await wait(2400); if (!mounted) return

  runShowcase(i + 1)
}

onBeforeUnmount(() => { mounted = false; timers.forEach(clearTimeout) })

// Only honor redirects to same-origin paths to avoid open-redirect bugs
function safeRedirectTarget(value: unknown): string | null {
  if (typeof value !== 'string' || !value) return null
  if (!value.startsWith('/') || value.startsWith('//')) return null
  return value
}

const OAUTH_REDIRECT_STORAGE_NAME = 'dash:postSignInRedirect'

// Helper to extract error message from server response
function extractErrorMessage(error: any, fallback: string): string {
  const data = error?.data
  if (!data) return fallback
  if (Array.isArray(data.detail)) {
    return data.detail.map((d: any) => d.msg || d.message || JSON.stringify(d)).join('\n')
  }
  if (typeof data.detail === 'string') return data.detail
  if (data.message) return data.message
  return fallback
}
const pageLoaded = ref(false)

onMounted(async () => {
  try {
    const settings = await $fetch('/api/settings')
    if (settings?.oidc_providers?.length) {
      oidcProviders.value = settings.oidc_providers.filter((p: any) => p.enabled)
    }
    if (settings?.auth?.mode) {
      authMode.value = settings.auth.mode
    }
    smtpEnabled.value = settings?.smtp_enabled ?? false
    ldapEnabled.value = !!(settings as any)?.ldap_enabled
    ldapLogo.value = (settings as any)?.ldap_logo || 'ldap'
    ldapDirectories.value = (((settings as any)?.ldap_directories) || [])
      .filter((d: any) => d && d.id && d.name)
      .map((d: any) => ({ id: String(d.id), name: String(d.name) }))
    googleSignIn.value = !!(settings as any)?.google_oauth?.enabled
    googleLogo.value = (settings as any)?.google_oauth?.logo || 'google'
    signupEnabled.value = !!(settings as any)?.signup_enabled
    needsSetup.value = !!(settings as any)?.needs_setup
    const hv = (settings as any)?.hybrid_version
    if (hv) hybridVersion.value = hv
  } catch (_) {}
  const inviteError = route.query.error as string
  if (inviteError) {
    error_message.value = inviteError
  }
  const access_token = route.query.access_token as string
  if (access_token) {
    rawToken.value = access_token
    await getSession({ force: true })
    const org = await fetchOrganization()
    if (!org || !org.id) {
      navigateTo('/organizations/new')
    } else {
      let pendingRedirect: string | null = null
      try {
        pendingRedirect = safeRedirectTarget(sessionStorage.getItem(OAUTH_REDIRECT_STORAGE_NAME))
        sessionStorage.removeItem(OAUTH_REDIRECT_STORAGE_NAME)
      } catch (_) {}
      navigateTo(pendingRedirect || '/')
    }
    return
  }
  pageLoaded.value = true
  // kick off the agent-at-work showcase loop
  // runShowcase(0)  // replaced by <AuthShowcase/> pipeline
})


function persistRedirectForOAuth() {
  const target = safeRedirectTarget(route.query.redirect)
  try {
    if (target) {
      sessionStorage.setItem(OAUTH_REDIRECT_STORAGE_NAME, target)
    } else {
      sessionStorage.removeItem(OAUTH_REDIRECT_STORAGE_NAME)
    }
  } catch (_) {}
}

// First-run: create the super-admin, then sign in with the same credentials.
// Uses the existing public register router — its first-user path (user_count==0)
// allows creation and on_after_register elevates this account to super-admin +
// owner. After it exists, needs_setup is false on next load, so this is one-shot.
async function createAdmin() {
  isSubmitting.value = true
  error_message.value = ''
  try {
    await $fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.value,
        password: password.value,
        name: adminName.value || 'Admin',
      }),
    })
  } catch (error: any) {
    error_message.value = extractErrorMessage(error, 'Could not create the admin account.')
    isSubmitting.value = false
    return
  }
  // Account created — sign straight in with the same credentials.
  needsSetup.value = false
  await signInWithCredentials()
}

async function signInWithCredentials() {
  isSubmitting.value = true
  error_message.value = ''
  const route = useRoute();
  const redirectedFrom = safeRedirectTarget(route.query.redirect)

  const credentials = {
    username: email.value,
    password: password.value,
  };

  try {
    const response = await $fetch('/api/auth/jwt/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: qs.stringify(credentials),
    });

    if (response) {
      rawToken.value = response.access_token
      await getSession({ force: true })
      const org = await fetchOrganization();
      if (!org || !org.id) {
        navigateTo('/organizations/new');
      } else {
        navigateTo(redirectedFrom || '/');
      }
    } else {
      error_message.value = t('auth.invalidCredentials')
      isSubmitting.value = false
    }
  } catch (error: any) {
    error_message.value = extractErrorMessage(error, t('auth.invalidCredentials'))
    isSubmitting.value = false
  }
}

async function signInWithGoogle() {
  try {
    loadingProvider.value = 'google'
    persistRedirectForOAuth()
    const response = await $fetch('/api/auth/google/authorize', { method: 'GET' });
    if (response.authorization_url) {
      window.location.href = response.authorization_url;
    }
  } catch (error) {
    error_message.value = t('auth.googleInitError')
    loadingProvider.value = null
  }
}

async function signInWithProvider(name: string) {
  try {
    loadingProvider.value = name
    persistRedirectForOAuth()
    const response = await $fetch(`/api/auth/${name}/authorize`, { method: 'GET' })
    if ((response as any)?.authorization_url) {
      window.location.href = (response as any).authorization_url
    }
  } catch (error) {
    error_message.value = t('auth.providerInitError', { provider: name })
    loadingProvider.value = null
  }
}

// Enter LDAP mode: reveal the credential form so the user can type their directory
// username + password. On submit it posts to /api/auth/jwt/login (same as the local
// form) — the backend detects & performs the LDAP bind against the enabled directories.
function enterLdap(d: { id: string; name: string }) {
  ldapMode.value = true
  revealForm.value = true
  ldapDirName.value = d?.name || 'LDAP'
  error_message.value = ''
  nextTick(() => {
    const el = document.getElementById('email') as HTMLInputElement | null
    el?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    el?.focus()
  })
}
// Back to the normal provider list / email login.
function exitLdap() {
  ldapMode.value = false
  error_message.value = ''
}
</script>

<style scoped>
.cai-root {
  min-height: 100vh;
  width: 100%;
  background: #F5F6F8;
  color: #1A1611;
  display: flex;
  flex-direction: column;
  font-family: 'Hanken Grotesk', system-ui, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.cai-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 44px;
  max-width: 1500px;
  margin: 0 auto;
  width: 100%;
  flex-shrink: 0;
}
.cai-main {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 1.04fr 1fr;
  gap: 48px;
  max-width: 1500px;
  margin: 0 auto;
  width: 100%;
  padding: 0 44px 16px;
}
.cai-left {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding-left: 72px;   /* nudge the form a little right, toward the panel */
  min-height: 0;
}
.cai-h1 {
  font-family: 'Spectral', ui-serif, Georgia, serif;
  font-weight: 500;
  font-size: 42px;
  line-height: 1.08;
  letter-spacing: -.015em;
  margin: 0 0 12px;
  color: #1c1e22;
}
@media (max-width: 1024px) {
  .cai-main { grid-template-columns: 1fr; }
  .cai-right { display: none; }
  .cai-header, .cai-main { padding-left: 24px; padding-right: 24px; }
  .cai-left { padding-left: 0; }
  .cai-h1 { font-size: 34px; }
}

.cai-field:focus-within { border-color: #C2541E !important; box-shadow: 0 0 0 4px rgba(194,84,30,.12) !important; }
.cai-field { transition: border-color .16s, box-shadow .16s; }
.cai-link:hover { color: #C2541E !important; }

/* ── ONE unified button grammar for every provider (ported from the DocSensei/ARIA .btn system) ── */
.cai-btn-stack { display: flex; flex-direction: column; gap: 10px; }
.btn {
  width: 100%;
  min-height: 48px;
  display: flex; align-items: center; justify-content: center; gap: 10px;
  border: 1px solid #E4D9CA;
  border-radius: 11px;
  background: #FBFBFC;
  color: #352F27;
  font-family: inherit; font-size: 14.5px; font-weight: 600;
  padding: 0 16px;
  cursor: pointer;
  transition: border-color .15s, background .15s, box-shadow .15s, transform .08s, color .15s;
}
.btn:hover { border-color: #C9BEAF; background: #FFFFFF; transform: translateY(-1px); }
.btn:active { transform: translateY(0); }
.btn:disabled { opacity: .55; cursor: not-allowed; transform: none; }
.btn-ico { width: 17px; height: 17px; display: inline-flex; flex-shrink: 0; }
/* tinted = faint accent wash for SSO / enterprise / LDAP */
.btn.tinted { background: #FBF7F1; border-color: #ECE3D5; }
.btn.tinted:hover { border-color: #C2541E; background: #FCF3EA; color: #A8330F; }
/* clay = dark primary for the local "Continue with email" submit */
.btn.clay {
  background: #1A1611; color: #fff; border-color: #1A1611; font-size: 15px;
  box-shadow: 0 10px 24px -12px rgba(26,22,17,.7);
}
.btn.clay:hover { background: #000; border-color: #000; color: #fff; transform: translateY(-1px); }
.btn.clay:active { transform: translateY(1px); }
.btn.clay:disabled { opacity: .6; }

/* LDAP-mode banner (directory sign-in header + back link) */
.cai-ldap-note {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  margin: 2px 0 12px; padding: 9px 13px;
  background: #FBF7F1; border: 1px solid #ECE3D5; border-radius: 11px;
  font-size: 12.5px; font-weight: 600; color: #8A7F70;
}
.cai-back { border: none; background: none; color: #C2541E; font-family: inherit; font-size: 12.5px; font-weight: 600; cursor: pointer; padding: 0; }
.cai-back:hover { text-decoration: underline; }

@keyframes cai-pulse { 0%,100% { opacity:1; transform:scale(1);} 50% { opacity:.45; transform:scale(.82);} }
@keyframes cai-rise { from { opacity:0; transform:translateY(14px) scale(.97);} to { opacity:1; transform:translateY(0) scale(1);} }
@keyframes cai-fade { from { opacity:0;} to { opacity:1;} }
@keyframes cai-glow { 0%,100% { box-shadow:0 0 0 1px rgba(214,112,55,.3), 0 18px 50px -20px rgba(214,112,55,.5);} 50% { box-shadow:0 0 0 1px rgba(214,112,55,.5), 0 22px 60px -16px rgba(214,112,55,.72);} }
@keyframes cai-blink { 0%,49% { opacity:1;} 50%,100% { opacity:0;} }
@keyframes cai-drift { 0% { background-position:0 0;} 100% { background-position:36px 36px;} }
@keyframes cai-orb { 0%,100% { transform:translate(0,0) scale(1); opacity:.5;} 50% { transform:translate(24px,-18px) scale(1.18); opacity:.85;} }
@keyframes cai-orb2 { 0%,100% { transform:translate(0,0) scale(1); opacity:.35;} 50% { transform:translate(-20px,16px) scale(1.2); opacity:.6;} }
@keyframes cai-spin { to { transform:rotate(360deg);} }
@keyframes cai-pop { 0% { opacity:0; transform:scale(.6);} 60% { transform:scale(1.12);} 100% { opacity:1; transform:scale(1);} }
@keyframes cai-bob { 0%,100% { transform:translateY(0);} 50% { transform:translateY(-5px);} }

@media (prefers-reduced-motion: reduce) {
  .cai-root *, .cai-root *::before, .cai-root *::after { animation: none !important; }
}
</style>
