<template>
  <!-- Agent app page (ChatGPT-Work style) for a Studio / File agent.
       Try now → a chat bound to this agent · Configure & Train → the workbench.
       ⋮ menu → Share (access control) · Change icon · Delete (double-confirm). -->
  <div class="bg-[#FBFBFC] h-full overflow-y-auto text-[#1c1e22]">
    <div class="max-w-[1120px] mx-auto px-6 md:px-8 py-6">

      <!-- breadcrumb -->
      <div class="flex items-center gap-1.5 text-[13px] text-[#6b7280]">
        <NuxtLink to="/plugins" class="hover:text-[#1c1e22]">Plugins</NuxtLink>
        <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        <NuxtLink to="/plugins?tab=agents" class="hover:text-[#1c1e22]">Agents</NuxtLink>
        <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        <span class="text-[#1c1e22] font-medium">{{ title }}</span>
      </div>

      <div v-if="loading" class="mt-10 text-[#9aa0aa] text-[14px]">Loading agent…</div>

      <div v-else>
        <!-- header -->
        <div class="mt-6 flex items-start gap-4">
          <button type="button" @click="openIcon" title="Change icon"
            class="relative w-14 h-14 rounded-2xl grid place-items-center text-white shrink-0 group"
            :style="avatarEmoji ? 'background:#F1ECE4' : (isFile ? fileGradient : studioGradient)">
            <span v-if="avatarEmoji" class="text-[28px] leading-none">{{ avatarEmoji }}</span>
            <Icon v-else :name="isFile ? 'heroicons:document-text' : 'heroicons:rectangle-group'" class="w-7 h-7" />
            <span class="absolute inset-0 rounded-2xl bg-black/0 group-hover:bg-black/25 grid place-items-center opacity-0 group-hover:opacity-100 transition">
              <Icon name="heroicons:pencil" class="w-4 h-4 text-white" />
            </span>
          </button>
          <div class="flex-1 min-w-0 pt-0.5">
            <div class="flex items-start justify-between gap-3 flex-wrap">
              <div class="min-w-0">
                <h1 class="text-[23px] font-semibold tracking-tight" style="font-family:'Spectral',ui-serif,Georgia,serif">
                  {{ title }}
                  <span class="align-middle ml-2 text-[10.5px] font-bold uppercase px-2 py-0.5 rounded-full"
                    :class="isFile ? 'bg-[#E6F0FA] text-[#2C6EB5]' : 'bg-[#F1EDE6] text-[#8a5a1f]'">{{ isFile ? 'File' : 'Studio' }}</span>
                </h1>
                <p class="mt-0.5 text-[14px] text-[#6b7280]">{{ metaLine }}</p>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <NuxtLink :to="`/studios/${id}`"
                  class="inline-flex items-center gap-1.5 rounded-lg border border-[#E7EAEE] bg-white px-4 py-2 text-[13px] font-semibold text-[#1c1e22] hover:bg-[#F5F6F8] hover:border-[#E8C9B5]">
                  <Icon name="heroicons:adjustments-horizontal" class="w-4 h-4" /> Configure &amp; Train
                </NuxtLink>
                <button @click="openChat()" :disabled="starting"
                  class="inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] text-white px-4 py-2 text-[13px] font-semibold hover:bg-[#A8330F] disabled:opacity-50">
                  <Icon name="heroicons:chat-bubble-left-right" class="w-4 h-4" /> {{ starting ? 'Opening…' : 'Try now' }}
                </button>
                <!-- ⋮ menu -->
                <div class="relative">
                  <button @click="menuOpen = !menuOpen" title="More"
                    class="w-9 h-9 grid place-items-center rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:bg-[#F5F6F8]">
                    <Icon name="heroicons:ellipsis-vertical" class="w-5 h-5" />
                  </button>
                  <div v-if="menuOpen" class="absolute right-0 mt-1.5 w-52 bg-white border border-[#E7EAEE] rounded-xl shadow-lg py-1.5 z-30" @mouseleave="menuOpen = false">
                    <button @click="menuOpen=false; openShare()" class="w-full flex items-center gap-2.5 px-3.5 py-2 text-[13px] text-left hover:bg-[#F5F6F8]"><Icon name="heroicons:user-group" class="w-4 h-4 text-[#6b7280]" /> Share…</button>
                    <button @click="menuOpen=false; openIcon()" class="w-full flex items-center gap-2.5 px-3.5 py-2 text-[13px] text-left hover:bg-[#F5F6F8]"><Icon name="heroicons:photo" class="w-4 h-4 text-[#6b7280]" /> Change icon</button>
                    <div class="my-1 border-t border-[#EEF0F3]"></div>
                    <button @click="menuOpen=false; openDelete()" class="w-full flex items-center gap-2.5 px-3.5 py-2 text-[13px] text-left text-[#B42318] hover:bg-[#FDF2F0]"><Icon name="heroicons:trash" class="w-4 h-4" /> Delete agent</button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- inline icon picker -->
        <div v-if="iconOpen" class="mt-3 rounded-xl border border-[#E7EAEE] bg-white p-3 flex items-center gap-2 flex-wrap">
          <span class="text-[12px] text-[#6b7280] mr-1">Pick an icon:</span>
          <button v-for="e in EMOJI" :key="e" @click="setIcon(e)"
            class="w-9 h-9 rounded-lg border border-[#EEF0F3] hover:border-[#C2541E] grid place-items-center text-[18px]">{{ e }}</button>
          <button @click="setIcon('')" class="text-[12px] text-[#9aa0aa] hover:text-[#6b7280] ml-1">Reset</button>
        </div>

        <!-- suggested-prompt hero -->
        <div class="mt-6 rounded-2xl border border-[#E8C9B5] p-5 md:p-6"
          style="background: linear-gradient(140deg,#FBEFE4 0%,#F4E5DA 45%,#FFFFFF 100%);">
          <div class="flex flex-col items-center gap-2.5">
            <button v-for="(p, i) in starters" :key="i" @click="openChat(p)"
              class="group w-full max-w-[620px] flex items-center gap-2.5 rounded-full bg-white border border-[#E7EAEE] px-4 py-2.5 text-left hover:border-[#E8C9B5] transition-colors shadow-sm">
              <span class="w-4 h-4 grid place-items-center shrink-0 text-[#C2541E]"><Icon name="heroicons:document-text" class="w-4 h-4" /></span>
              <span class="text-[13px] font-bold text-[#C2541E] shrink-0">{{ shortName }}</span>
              <span class="text-[13.5px] text-[#1c1e22] min-w-0 flex-1">{{ p }}</span>
              <span class="w-6 h-6 rounded-full bg-[#F5F6F8] grid place-items-center shrink-0 group-hover:bg-[#EEE1D6]"><Icon name="heroicons:arrow-right" class="w-3.5 h-3.5 text-[#6b7280]" /></span>
            </button>
          </div>
        </div>

        <p v-if="description" class="mt-6 text-[14px] leading-[1.75] text-[#6b7280]">{{ description }}</p>

        <!-- Capabilities -->
        <div class="mt-8">
          <h2 class="text-[16px] font-semibold">Capabilities <span class="text-[#9aa0aa] font-normal">{{ capabilities.length }}</span></h2>
          <div class="mt-2 border-t border-[#E7EAEE]"></div>
          <div v-for="c in capabilities" :key="c.title" class="flex items-center gap-3.5 py-3.5 border-b border-[#EEF0F3]">
            <span class="w-9 h-9 rounded-[11px] bg-[#F6EBE3] text-[#C2541E] grid place-items-center shrink-0"><Icon :name="c.icon" class="w-5 h-5" /></span>
            <div class="min-w-0 flex-1">
              <div class="text-[14px] font-medium">{{ c.title }}</div>
              <div class="text-[13px] text-[#6b7280]">{{ c.sub }}</div>
            </div>
            <span class="text-[10.5px] font-bold uppercase tracking-[0.05em] text-[#2F7D52] bg-[#EAF6EE] px-2 py-1 rounded-md shrink-0">Enabled</span>
          </div>
        </div>

        <!-- Information -->
        <div class="mt-8">
          <h2 class="text-[16px] font-semibold">Information</h2>
          <div class="mt-2 border-t border-[#E7EAEE]"></div>
          <dl class="text-[14px]">
            <div v-for="row in infoRows" :key="row.k" class="flex py-2.5 border-b border-[#EEF0F3]">
              <dt class="w-40 shrink-0 text-[#6b7280]">{{ row.k }}</dt>
              <dd class="text-[#1c1e22]">{{ row.v }}</dd>
            </div>
          </dl>
        </div>
      </div>
    </div>

    <!-- ============ SHARE / ACCESS CONTROL ============ -->
    <div v-if="shareOpen" class="fixed inset-0 z-50 bg-black/40 grid place-items-center px-4" @click.self="shareOpen=false">
      <div class="w-full max-w-[520px] bg-white rounded-2xl shadow-xl p-6 max-h-[86vh] overflow-y-auto">
        <div class="flex items-center justify-between">
          <h3 class="text-[18px] font-semibold" style="font-family:'Spectral',ui-serif,Georgia,serif">Share &amp; access</h3>
          <button @click="shareOpen=false" class="w-7 h-7 grid place-items-center rounded-lg text-[#9aa0aa] hover:bg-[#F5F6F8]"><Icon name="heroicons:x-mark" class="w-5 h-5" /></button>
        </div>

        <!-- visibility -->
        <div class="mt-4 flex items-center gap-3 rounded-xl border border-[#E7EAEE] p-3">
          <Icon :name="scopeIcon" class="w-5 h-5 text-[#6b7280] shrink-0" />
          <div class="flex-1">
            <div class="inline-flex items-center gap-1 bg-[#F5F6F8] border border-[#E7EAEE] rounded-lg p-0.5">
              <button v-for="s in SCOPES" :key="s.v" @click="setScope(s.v)"
                class="px-3 py-1 rounded-md text-[12.5px] font-medium transition-colors"
                :class="shareScope===s.v ? 'bg-white text-[#1c1e22] shadow-sm' : 'text-[#6b7280]'">{{ s.label }}</button>
            </div>
            <div class="text-[11.5px] text-[#9aa0aa] mt-1">{{ scopeHint }}</div>
          </div>
        </div>

        <!-- access list -->
        <div class="mt-4 flex items-center justify-between">
          <span class="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#9aa0aa]">Access list</span>
          <button @click="addOpen=true" class="text-[12.5px] font-semibold text-[#C2541E] inline-flex items-center gap-1"><Icon name="heroicons:plus" class="w-4 h-4" /> Add access</button>
        </div>
        <div class="mt-2 rounded-xl border border-[#E7EAEE] divide-y divide-[#EEF0F3]">
          <div v-if="!members.length && !groupGrants.length" class="px-3.5 py-4 text-[12.5px] text-[#9aa0aa]">No one added yet — Private to you.</div>
          <div v-for="m in members" :key="'u'+m.user_id" class="flex items-center gap-2.5 px-3.5 py-2.5">
            <span class="w-7 h-7 rounded-full bg-[#EEF0F3] grid place-items-center text-[11px] font-semibold text-[#6b7280]">{{ initials(m.user_name || m.user_email) }}</span>
            <div class="min-w-0 flex-1"><div class="text-[13px] truncate">{{ m.user_name || m.user_email }}</div></div>
            <span v-if="m.role==='owner'" class="text-[10px] font-bold uppercase text-[#9aa0aa]">Owner</span>
            <template v-else>
              <select :value="m.role" @change="changeRole(m.user_id, $event.target.value)" class="text-[11px] font-semibold border border-[#E7EAEE] rounded-md px-1.5 py-1 bg-white">
                <option value="viewer">READ</option><option value="editor">WRITE</option>
              </select>
              <button @click="removeMember(m.user_id)" class="w-6 h-6 grid place-items-center rounded text-[#9aa0aa] hover:bg-[#F5F6F8]"><Icon name="heroicons:x-mark" class="w-4 h-4" /></button>
            </template>
          </div>
          <div v-for="g in groupGrants" :key="'g'+g.group_id" class="flex items-center gap-2.5 px-3.5 py-2.5">
            <span class="w-7 h-7 rounded-full bg-[#EAF6EE] grid place-items-center text-[#2F7D52]"><Icon name="heroicons:user-group" class="w-4 h-4" /></span>
            <div class="min-w-0 flex-1"><div class="text-[13px] truncate">{{ g.name }} <span class="text-[#9aa0aa]">· {{ g.member_count }}</span></div></div>
            <select :value="g.permission" @change="changeGroup(g.group_id, $event.target.value)" class="text-[11px] font-semibold border border-[#E7EAEE] rounded-md px-1.5 py-1 bg-white">
              <option value="read">READ</option><option value="write">WRITE</option>
            </select>
            <button @click="removeGroup(g.group_id)" class="w-6 h-6 grid place-items-center rounded text-[#9aa0aa] hover:bg-[#F5F6F8]"><Icon name="heroicons:x-mark" class="w-4 h-4" /></button>
          </div>
        </div>
        <div class="text-[11px] text-[#9aa0aa] mt-2">READ = chat &amp; view · WRITE = edit &amp; train</div>
      </div>
    </div>

    <!-- ============ ADD ACCESS ============ -->
    <div v-if="addOpen" class="fixed inset-0 z-[60] bg-black/40 grid place-items-center px-4" @click.self="addOpen=false">
      <div class="w-full max-w-[440px] bg-white rounded-2xl shadow-xl p-5 max-h-[80vh] flex flex-col">
        <div class="flex items-center justify-between mb-3">
          <h3 class="text-[16px] font-semibold">Add access</h3>
          <button @click="addOpen=false" class="w-7 h-7 grid place-items-center rounded-lg text-[#9aa0aa] hover:bg-[#F5F6F8]"><Icon name="heroicons:x-mark" class="w-5 h-5" /></button>
        </div>
        <div class="flex items-center gap-2 bg-[#F5F6F8] border border-[#E7EAEE] rounded-lg px-3 py-2 mb-2">
          <Icon name="heroicons:magnifying-glass" class="w-4 h-4 text-[#9aa0aa]" />
          <input v-model="addSearch" placeholder="Search users or groups…" class="bg-transparent text-[13px] outline-none flex-1" />
        </div>
        <div class="flex-1 overflow-y-auto">
          <div v-if="filteredGroups.length" class="text-[10.5px] font-semibold uppercase text-[#9aa0aa] px-1 mt-1 mb-1">Groups</div>
          <button v-for="g in filteredGroups" :key="g.id" @click="pick={type:'group',id:g.id,name:g.name}"
            class="w-full flex items-center gap-2.5 px-2 py-2 rounded-lg text-left hover:bg-[#F5F6F8]" :class="pick.type==='group'&&pick.id===g.id?'bg-[#F5E4D8]':''">
            <Icon name="heroicons:user-group" class="w-4 h-4 text-[#2F7D52]" /><span class="text-[13px] flex-1 truncate">{{ g.name }}</span><span class="text-[11px] text-[#9aa0aa]">{{ g.member_count }}</span>
          </button>
          <div v-if="filteredUsers.length" class="text-[10.5px] font-semibold uppercase text-[#9aa0aa] px-1 mt-2 mb-1">Users</div>
          <button v-for="u in filteredUsers" :key="u.user_id" @click="pick={type:'user',id:u.email,name:u.name||u.email}"
            class="w-full flex items-center gap-2.5 px-2 py-2 rounded-lg text-left hover:bg-[#F5F6F8]" :class="pick.type==='user'&&pick.id===u.email?'bg-[#F5E4D8]':''">
            <span class="w-6 h-6 rounded-full bg-[#EEF0F3] grid place-items-center text-[10px] font-semibold text-[#6b7280]">{{ initials(u.name||u.email) }}</span>
            <span class="text-[13px] flex-1 truncate">{{ u.name || u.email }}</span>
          </button>
        </div>
        <div class="mt-3 flex items-center justify-between">
          <div class="inline-flex items-center gap-1 bg-[#F5F6F8] border border-[#E7EAEE] rounded-lg p-0.5">
            <button @click="addRole='read'" class="px-3 py-1 rounded-md text-[12px] font-medium" :class="addRole==='read'?'bg-white shadow-sm':'text-[#6b7280]'">READ</button>
            <button @click="addRole='write'" class="px-3 py-1 rounded-md text-[12px] font-medium" :class="addRole==='write'?'bg-white shadow-sm':'text-[#6b7280]'">WRITE</button>
          </div>
          <button @click="doAdd" :disabled="!pick.id || adding" class="rounded-lg bg-[#C2541E] text-white px-4 py-2 text-[13px] font-semibold hover:bg-[#A8330F] disabled:opacity-50">{{ adding?'Adding…':'Add' }}</button>
        </div>
      </div>
    </div>

    <!-- ============ DELETE (double confirm) ============ -->
    <div v-if="delOpen" class="fixed inset-0 z-[70] bg-black/40 grid place-items-center px-4" @click.self="closeDelete()">
      <div class="w-full max-w-[440px] bg-white rounded-2xl shadow-xl p-6">
        <template v-if="delStep===1">
          <h3 class="text-[17px] font-semibold text-[#B42318]">Delete “{{ title }}”?</h3>
          <p class="mt-2 text-[13px] text-[#6b7280]">This removes the agent, its training, chats and shares. This cannot be undone.</p>
          <div class="mt-5 flex justify-end gap-2">
            <button @click="closeDelete()" class="rounded-lg border border-[#E7EAEE] bg-white px-3.5 py-2 text-[13px] font-medium text-[#565b64] hover:bg-[#F5F6F8]">Cancel</button>
            <button @click="delStep=2" class="rounded-lg bg-[#B42318] text-white px-3.5 py-2 text-[13px] font-semibold hover:bg-[#8f1c13]">Delete</button>
          </div>
        </template>
        <template v-else>
          <h3 class="text-[17px] font-semibold">Confirm delete</h3>
          <p class="mt-2 text-[13px] text-[#6b7280]">Type the agent name to confirm:</p>
          <div class="mt-1 text-[12px] font-mono text-[#9aa0aa] select-none">{{ title }}</div>
          <input v-model="delConfirm" @keyup.enter="doDelete" placeholder="Type name…" class="mt-1.5 w-full px-3 py-2.5 text-[14px] rounded-xl bg-[#FBFAF8] border border-[#E7EAEE] focus:outline-none focus:border-[#B42318]" />
          <div class="mt-5 flex justify-end gap-2">
            <button @click="closeDelete()" class="rounded-lg border border-[#E7EAEE] bg-white px-3.5 py-2 text-[13px] font-medium text-[#565b64] hover:bg-[#F5F6F8]">Cancel</button>
            <button @click="doDelete" :disabled="delConfirm.trim()!==title || deleting" class="rounded-lg bg-[#B42318] text-white px-3.5 py-2 text-[13px] font-semibold hover:bg-[#8f1c13] disabled:opacity-40">{{ deleting?'Deleting…':'Delete forever' }}</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'

definePageMeta({ auth: true, layout: 'default' })

const route = useRoute()
const router = useRouter()
const id = computed(() => String(route.params.id || ''))

const fileGradient = 'background: linear-gradient(135deg,#3A6EA5,#7fb0e0);'
const studioGradient = 'background: linear-gradient(135deg,#C2541E,#e08a4f);'
const EMOJI = ['📄','📊','💼','💰','🧮','🏥','⚖️','🛒','🎯','🧠','📈','🗂️']

interface Studio { id: string; name: string; description?: string; persona?: string; avatar?: string; config?: any; share_scope?: string }
const studio = ref<Studio | null>(null)
const loading = ref(true)
const starting = ref(false)
const menuOpen = ref(false)

const isFile = computed(() => (studio.value?.config?.agent_kind) === 'file')
const title = computed(() => studio.value?.name || 'Agent')
const avatarEmoji = computed(() => { const a = studio.value?.avatar || ''; return (a && a.length <= 4) ? a : '' })
const shortName = computed(() => { const n = title.value.split('·')[0].trim(); return (n.length > 14 ? n.slice(0, 14) : n) || title.value })
const description = computed(() => studio.value?.description || studio.value?.persona || '')
const metaLine = computed(() => {
  const bits = [isFile.value ? 'File agent' : 'Studio agent']
  const m = studio.value?.config?.train_model_id || studio.value?.config?.model_id
  if (m) bits.push(prettyModel(String(m)))
  bits.push(scopeLabel.value)
  const n = members.value.length + groupGrants.value.length
  if (n) bits.push(`${n} shared`)
  return bits.join(' · ')
})
const starters = computed<string[]>(() => {
  const cs = studio.value?.config?.conversation_starters
  if (Array.isArray(cs) && cs.length) return cs.slice(0, 3).map((x: any) => typeof x === 'string' ? x : (x?.text || x?.prompt || '')).filter(Boolean)
  return ['Summarize what this data shows and the key trends.', 'What are the top drivers behind the main metric?', 'Build a dashboard of the most important metrics.']
})
const capabilities = [
  { icon: 'heroicons:cube', title: 'Semantic model & querying', sub: 'Understand tables, measures and relationships; answer over your files' },
  { icon: 'heroicons:presentation-chart-bar', title: 'Report & dashboard authoring', sub: 'Generate visuals, dashboards and scheduled reports from prompts' },
  { icon: 'heroicons:document-duplicate', title: 'Deck / doc / sheet builder', sub: 'Turn any answer into a branded deck, doc or workbook' },
  { icon: 'heroicons:academic-cap', title: 'Continuous training', sub: 'Keep grounding fresh — retrain on new files' },
]
const infoRows = computed(() => {
  const c = studio.value?.config || {}; const m = c.train_model_id || c.model_id
  return [
    { k: 'Type', v: (isFile.value ? 'File agent' : 'Studio agent') + ' · ' + scopeLabel.value },
    { k: 'Model', v: m ? prettyModel(String(m)) : 'Org default' },
    { k: 'Capabilities', v: 'Query, Report, Build files, Train' },
    { k: 'Grounding', v: isFile.value ? 'Uploaded files (no live connectors)' : 'Pinned sources' },
  ]
})
function prettyModel(m: string) { if (/^[0-9a-f-]{30,}$/i.test(m)) return 'Custom model'; const t = m.split('/').pop() || m; return t.replace(/[-_]/g, ' ').replace(/\b\w/g, (ch) => ch.toUpperCase()) }
function initials(s: string) { return (s || '?').trim().split(/\s+/).slice(0,2).map(w=>w[0]).join('').toUpperCase() }

async function loadStudio() {
  loading.value = true
  try { const { data } = await useMyFetch<Studio>(`/studios/${id.value}`, { method: 'GET' }); studio.value = (data.value as Studio) || null } catch { studio.value = null } finally { loading.value = false }
}

async function openChat(prompt?: string) {
  if (starting.value) return
  starting.value = true
  try {
    const { data } = await useMyFetch<any>('/reports', { method: 'POST', body: { title: `${title.value} chat`, studio_id: id.value } })
    const rid = (data.value as any)?.id
    if (rid) await navigateTo(`/reports/${rid}${prompt ? `?prompt=${encodeURIComponent(prompt)}` : ''}`)
  } catch { /* stay */ } finally { starting.value = false }
}
function copyLink() { try { navigator.clipboard?.writeText(window.location.href) } catch { /* ignore */ } }

// ── icon ──
const iconOpen = ref(false)
function openIcon() { iconOpen.value = !iconOpen.value }
async function setIcon(e: string) {
  try { await useMyFetch(`/studios/${id.value}`, { method: 'PATCH', body: { avatar: e } }); if (studio.value) studio.value.avatar = e } catch { /* ignore */ }
  iconOpen.value = false
}

// ── share / access ──
const shareOpen = ref(false)
const members = ref<any[]>([])
const groupGrants = ref<any[]>([])
const shareScope = ref('private')
const SCOPES = [{ v: 'private', label: 'Private' }, { v: 'org', label: 'Team' }, { v: 'link', label: 'Link' }]
const scopeLabel = computed(() => shareScope.value === 'org' ? 'Team' : (shareScope.value === 'link' ? 'Link' : 'Private'))
const scopeIcon = computed(() => shareScope.value === 'org' ? 'heroicons:user-group' : (shareScope.value === 'link' ? 'heroicons:link' : 'heroicons:lock-closed'))
const scopeHint = computed(() => shareScope.value === 'org' ? 'Everyone in your org can view.' : (shareScope.value === 'link' ? 'Anyone with the link can view (read-only).' : 'Only people you add can access.'))

async function openShare() { shareOpen.value = true; await Promise.all([loadMembers(), loadGroupGrants()]) ; shareScope.value = studio.value?.share_scope || 'private' }
async function loadMembers() { try { const { data } = await useMyFetch<any[]>(`/studios/${id.value}/members`, { method: 'GET' }); members.value = (data.value as any[]) || [] } catch { members.value = [] } }
async function loadGroupGrants() { try { const { data } = await useMyFetch<any[]>(`/studios/${id.value}/group-grants`, { method: 'GET' }); groupGrants.value = (data.value as any[]) || [] } catch { groupGrants.value = [] } }
async function setScope(v: string) { shareScope.value = v; try { await useMyFetch(`/studios/${id.value}/share`, { method: 'PATCH', body: { share_scope: v } }); if (studio.value) studio.value.share_scope = v } catch { /* ignore */ } }
async function changeRole(uid: string, role: string) { try { await useMyFetch(`/studios/${id.value}/members/${uid}`, { method: 'PATCH', body: { role } }); await loadMembers() } catch { /* ignore */ } }
async function removeMember(uid: string) { try { await useMyFetch(`/studios/${id.value}/members/${uid}`, { method: 'DELETE' }); await loadMembers() } catch { /* ignore */ } }
async function changeGroup(gid: string, permission: string) { try { await useMyFetch(`/studios/${id.value}/group-grants`, { method: 'POST', body: { group_id: gid, permission } }); await loadGroupGrants() } catch { /* ignore */ } }
async function removeGroup(gid: string) { try { await useMyFetch(`/studios/${id.value}/group-grants/${gid}`, { method: 'DELETE' }); await loadGroupGrants() } catch { /* ignore */ } }

// ── add access ──
const addOpen = ref(false)
const addSearch = ref('')
const addRole = ref<'read' | 'write'>('read')
const pick = ref<{ type: string; id: string; name: string }>({ type: '', id: '', name: '' })
const adding = ref(false)
const contacts = ref<any[]>([])
const orgGroups = ref<any[]>([])
async function loadPickers() {
  try { const { data } = await useMyFetch<any[]>('/me/contacts', { method: 'GET' }); contacts.value = (data.value as any[]) || [] } catch { contacts.value = [] }
  try {
    const { data: orgs } = await useMyFetch<any[]>('/organizations', { method: 'GET' })
    const oid = (orgs.value as any[])?.[0]?.id
    if (oid) { const { data } = await useMyFetch<any[]>(`/organizations/${oid}/groups`, { method: 'GET' }); orgGroups.value = (data.value as any[]) || [] }
  } catch { orgGroups.value = [] }
}
const takenUsers = computed(() => new Set(members.value.map(m => (m.user_email || '').toLowerCase())))
const takenGroups = computed(() => new Set(groupGrants.value.map(g => g.group_id)))
const filteredUsers = computed(() => { const q = addSearch.value.toLowerCase(); return contacts.value.filter(u => !takenUsers.value.has((u.email || '').toLowerCase()) && (!q || (u.name || u.email || '').toLowerCase().includes(q))).slice(0, 20) })
const filteredGroups = computed(() => { const q = addSearch.value.toLowerCase(); return orgGroups.value.filter(g => !takenGroups.value.has(g.id) && (!q || (g.name || '').toLowerCase().includes(q))).slice(0, 20) })
async function doAdd() {
  if (!pick.value.id || adding.value) return
  adding.value = true
  try {
    if (pick.value.type === 'user') { await useMyFetch(`/studios/${id.value}/members`, { method: 'POST', body: { email: pick.value.id, role: addRole.value === 'write' ? 'editor' : 'viewer' } }); await loadMembers() }
    else { await useMyFetch(`/studios/${id.value}/group-grants`, { method: 'POST', body: { group_id: pick.value.id, permission: addRole.value } }); await loadGroupGrants() }
    addOpen.value = false; pick.value = { type: '', id: '', name: '' }; addSearch.value = ''
  } catch { /* ignore */ } finally { adding.value = false }
}

// ── delete (double confirm) ──
const delOpen = ref(false)
const delStep = ref(1)
const delConfirm = ref('')
const deleting = ref(false)
function openDelete() { delOpen.value = true; delStep.value = 1; delConfirm.value = '' }
function closeDelete() { delOpen.value = false }
async function doDelete() {
  if (delConfirm.value.trim() !== title.value || deleting.value) return
  deleting.value = true
  try { await useMyFetch(`/studios/${id.value}`, { method: 'DELETE' }); await navigateTo('/plugins?tab=agents') } catch { deleting.value = false }
}

onMounted(async () => { await loadStudio(); loadMembers(); loadGroupGrants(); loadPickers() })
</script>
