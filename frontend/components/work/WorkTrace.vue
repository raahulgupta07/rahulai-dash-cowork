<template>
  <!--
    WorkTrace — ONE unified transparent-trace renderer for the durable Work-task
    event log. Consumes the append-only events array (GET /api/tasks/{id}/events)
    and renders it like the approved mockup: an "Understood" header (summary +
    plan checklist + skills roster), a per-step trace with dots in a LEFT GUTTER
    and each step's OWN inline output, the answer as the final inline step, and an
    approval-gate card wired to POST /tasks/{id}/approvals/{cid}. Theme-aware,
    fail-soft, no emoji (heroicons only). ADDITIVE — does not touch legacy stepMap.
  -->
  <div class="work-trace">
    <!-- ── Understood header ─────────────────────────────────────── -->
    <div v-if="showUnderstood" class="understood">
      <div class="u-ey"><UIcon name="i-heroicons-sparkles" class="w-3 h-3" /> Understood</div>
      <div v-if="model.understood.summary" class="u-txt">{{ model.understood.summary }}</div>
      <div v-if="model.understood.planTasks.length" class="plan">
        <div v-for="(t, i) in model.understood.planTasks" :key="i" class="ptask" :class="t.state">
          <span class="box">
            <UIcon v-if="t.state === 'done'" name="i-heroicons-check" class="w-2.5 h-2.5" />
            <UIcon v-else-if="t.state === 'now'" name="i-heroicons-arrow-path" class="w-2.5 h-2.5 spin" />
          </span>
          {{ t.label }}
        </div>
      </div>
      <div v-if="model.understood.skills.length" class="u-skills">
        Skills:
        <span v-for="(s, i) in model.understood.skills" :key="i" class="sk">
          <UIcon name="i-heroicons-sparkles" class="w-2.5 h-2.5" /> {{ s }}
        </span>
      </div>
    </div>

    <!-- ── context chips ─────────────────────────────────────────── -->
    <div v-if="model.contextChips.length" class="chips">
      <span v-for="(c, i) in model.contextChips" :key="i" class="chip">{{ c }}</span>
    </div>

    <!-- ── trace ─────────────────────────────────────────────────── -->
    <div v-if="hasTrace" class="trace">
      <!-- steps -->
      <div v-for="step in model.steps" :key="step.id" class="step">
        <span class="node" :class="[step.node, { live: step.live }]"></span>
        <div class="srow">
          <UIcon :name="step.icon" class="ic" />
          <span class="lbl">{{ step.label }}</span>
          <span v-if="step.skill" class="sk-inline"><UIcon name="i-heroicons-sparkles" class="w-2.5 h-2.5" /> {{ step.skill }}</span>
          <span v-if="step.tag" class="tag">{{ step.tag }}</span>
          <span v-if="step.live" class="meta live">running…</span>
          <span v-else-if="step.meta" class="meta" :class="step.metaTone">{{ step.meta }}</span>
        </div>
        <div v-if="step.detail" class="detail">{{ step.detail }}</div>

        <!-- subagent lanes -->
        <div v-if="step.subagents && step.subagents.length" class="subs">
          <div v-for="sub in step.subagents" :key="sub.key" class="sub">
            <span class="av2">{{ sub.initials }}</span>
            <span class="who">{{ sub.who }}</span>
            <span class="dsc">{{ sub.desc }}</span>
            <span v-if="sub.skill" class="mini-sk">{{ sub.skill }}</span>
            <span class="st" :class="{ run: sub.running }">{{ sub.status }}</span>
          </div>
        </div>

        <!-- inline output -->
        <div v-if="step.output" class="out">
          <!-- table -->
          <template v-if="step.output.type === 'table'">
            <div class="out-h"><span class="ott">{{ step.output.title || 'Result' }}</span></div>
            <div class="scrollx">
              <table class="data">
                <thead><tr><th v-for="(c, ci) in step.output.columns" :key="ci">{{ c }}</th></tr></thead>
                <tbody>
                  <tr v-for="(row, ri) in step.output.rows" :key="ri">
                    <td v-for="(cell, cci) in row" :key="cci" :class="{ num: isNum(cell) }">{{ cell }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </template>
          <!-- chart -->
          <template v-else-if="step.output.type === 'chart'">
            <div class="out-h"><span class="ott">{{ step.output.title || 'Chart' }}</span></div>
            <div class="chart">
              <div class="bars">
                <div v-for="(b, bi) in step.output.bars" :key="bi" class="bar" :class="{ lead: bi === 0 }">
                  <span class="v">{{ b.display }}</span>
                  <div class="col" :style="{ height: barHeight(step.output, b) }"></div>
                  <span class="cap">{{ b.label }}</span>
                </div>
              </div>
            </div>
          </template>
          <!-- file -->
          <template v-else-if="step.output.type === 'file'">
            <div class="produced">
              <span class="bi"><UIcon name="i-heroicons-document" class="w-4 h-4" /></span>
              <div>
                <div class="nm">{{ step.output.name }}</div>
                <div v-if="step.output.meta" class="mt">{{ step.output.meta }}</div>
              </div>
              <a v-if="step.output.fileId" class="dl" :href="`/api/files/${step.output.fileId}/content`">Download</a>
            </div>
          </template>
          <!-- decision -->
          <template v-else-if="step.output.type === 'decision'">
            <div class="decision">
              <span class="dlvl" :class="step.output.level">{{ step.output.level }}</span>
              <span class="dtxt">{{ step.output.text }}</span>
            </div>
          </template>
          <!-- brief -->
          <template v-else-if="step.output.type === 'brief'">
            <div class="brief">{{ step.output.text }}</div>
          </template>
        </div>
      </div>

      <!-- approval gate -->
      <div v-if="model.gate && !model.gate.resolved" class="step">
        <span class="node amber live"></span>
        <div class="srow">
          <UIcon name="i-heroicons-pause-circle" class="ic" />
          <span class="lbl">Waiting for your approval</span>
          <span class="tag">confirmation</span>
          <span class="meta live">paused</span>
        </div>
        <div class="gate">
          <div class="gt"><UIcon name="i-heroicons-shield-check" class="w-3 h-3" /> {{ model.gate.title }}</div>
          <div class="gq">{{ model.gate.question }}</div>
          <div class="btns">
            <button class="allow" :disabled="approving" @click="respond(true)">Allow</button>
            <button class="deny" :disabled="approving" @click="respond(false)">Deny</button>
          </div>
        </div>
      </div>
      <div v-else-if="model.gate && model.gate.resolved" class="step">
        <span class="node" :class="model.gate.approved ? 'green' : 'terra'"></span>
        <div class="srow">
          <UIcon :name="model.gate.approved ? 'i-heroicons-check-circle' : 'i-heroicons-x-circle'" class="ic" />
          <span class="lbl">{{ model.gate.approved ? 'Approved' : 'Denied' }}</span>
          <span class="tag">confirmation</span>
        </div>
      </div>

      <!-- answer as the FINAL inline step -->
      <div v-if="model.answer" class="step">
        <span class="node answer"></span>
        <div class="srow">
          <UIcon name="i-heroicons-pencil" class="ic" />
          <span class="lbl">Answer</span>
          <span class="tag">answer</span>
        </div>
        <div class="answer">{{ model.answer }}</div>
      </div>

      <!-- error final step -->
      <div v-if="model.error" class="step">
        <span class="node" style="background: var(--wt-red); box-shadow: 0 0 0 1px var(--wt-red)"></span>
        <div class="srow">
          <UIcon name="i-heroicons-exclamation-triangle" class="ic" />
          <span class="lbl">Task failed</span>
          <span class="tag">error</span>
        </div>
        <div class="detail err">{{ model.error }}</div>
      </div>
    </div>

    <!-- empty state -->
    <div v-else-if="!showUnderstood" class="wt-empty">Waiting for the workforce to start…</div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { eventsToTrace } from '~/utils/workTraceMap'
import type { ChartOutput } from '~/utils/workTraceMap'

const props = defineProps<{
  events: any[]
  taskId: string
  status?: string
}>()

const model = computed(() => eventsToTrace(props.events || []))

const showUnderstood = computed(
  () =>
    !!model.value.understood.summary ||
    model.value.understood.planTasks.length > 0 ||
    model.value.understood.skills.length > 0,
)
const hasTrace = computed(
  () => model.value.steps.length > 0 || !!model.value.gate || !!model.value.answer || !!model.value.error,
)

function isNum(v: any): boolean {
  if (typeof v === 'number') return true
  const s = String(v).replace(/[$,%\s]/g, '')
  return s.length > 0 && !isNaN(Number(s))
}

function barHeight(output: ChartOutput, b: { value: number }): string {
  const max = Math.max(...output.bars.map((x) => x.value), 1)
  const pct = Math.max(6, Math.round((b.value / max) * 88))
  return `${pct}%`
}

// ── approval gate wiring ──
const approving = ref(false)
async function respond(approved: boolean) {
  const cid = model.value.gate?.confirmationId
  if (!cid || approving.value || !props.taskId) return
  approving.value = true
  try {
    await useMyFetch(`/tasks/${props.taskId}/approvals/${cid}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ approved }),
    })
  } catch {
    // fail-soft: parent poll will reconcile the gate on the next tick
  } finally {
    approving.value = false
  }
}
</script>

<style scoped>
/* Theme tokens ported from the approved mockup (work-chat-mock.html). */
.work-trace {
  --wt-bg: #f6f1e9;
  --wt-paper: #fffdf8;
  --wt-ink: #2a241c;
  --wt-ink-2: #5b5142;
  --wt-ink-3: #8c8272;
  --wt-line: #e8dfcf;
  --wt-line-2: #ded2be;
  --wt-terra: #b5551e;
  --wt-terra-deep: #9a3e12;
  --wt-terra-soft: #f1e4d6;
  --wt-tan-2: #e4d9c6;
  --wt-tan-3: #efe7d8;
  --wt-violet: #6c5ce0;
  --wt-violet-soft: #eceafb;
  --wt-green: #2e7d5b;
  --wt-green-soft: #e4f0e9;
  --wt-amber: #b4772e;
  --wt-red: #b23a2e;
  --wt-chip: #f1e9db;
  --wt-chip-ink: #7a6e5b;
  --wt-rail: #e1d5c1;
  --wt-serif: 'Spectral', Georgia, 'Iowan Old Style', 'Times New Roman', serif;
  --wt-sans: system-ui, -apple-system, 'Segoe UI', sans-serif;
  --wt-mono: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  font-family: var(--wt-sans);
  color: var(--wt-ink);
  line-height: 1.5;
}
@media (prefers-color-scheme: dark) {
  .work-trace {
    --wt-bg: #161310;
    --wt-paper: #201c16;
    --wt-ink: #efe7d8;
    --wt-ink-2: #bcb0a0;
    --wt-ink-3: #867b6a;
    --wt-line: #2f261c;
    --wt-line-2: #3a3024;
    --wt-terra: #e08a4d;
    --wt-terra-deep: #eba875;
    --wt-terra-soft: #31251b;
    --wt-tan-2: #463d2f;
    --wt-tan-3: #33291f;
    --wt-violet: #a99cf5;
    --wt-violet-soft: #282340;
    --wt-green: #5fb088;
    --wt-green-soft: #20301f;
    --wt-amber: #d9a24e;
    --wt-red: #e07a6c;
    --wt-chip: #2a2317;
    --wt-chip-ink: #b0a28a;
    --wt-rail: #3a3024;
  }
}
:root[data-theme='dark'] .work-trace {
  --wt-bg: #161310;
  --wt-paper: #201c16;
  --wt-ink: #efe7d8;
  --wt-ink-2: #bcb0a0;
  --wt-ink-3: #867b6a;
  --wt-line: #2f261c;
  --wt-line-2: #3a3024;
  --wt-terra: #e08a4d;
  --wt-terra-deep: #eba875;
  --wt-terra-soft: #31251b;
  --wt-tan-2: #463d2f;
  --wt-tan-3: #33291f;
  --wt-violet: #a99cf5;
  --wt-violet-soft: #282340;
  --wt-green: #5fb088;
  --wt-green-soft: #20301f;
  --wt-amber: #d9a24e;
  --wt-red: #e07a6c;
  --wt-chip: #2a2317;
  --wt-chip-ink: #b0a28a;
  --wt-rail: #3a3024;
}
:root[data-theme='light'] .work-trace {
  --wt-bg: #f6f1e9;
  --wt-paper: #fffdf8;
  --wt-ink: #2a241c;
  --wt-ink-2: #5b5142;
  --wt-ink-3: #8c8272;
  --wt-line: #e8dfcf;
  --wt-line-2: #ded2be;
  --wt-terra: #b5551e;
  --wt-terra-deep: #9a3e12;
  --wt-terra-soft: #f1e4d6;
  --wt-tan-2: #e4d9c6;
  --wt-tan-3: #efe7d8;
  --wt-violet: #6c5ce0;
  --wt-violet-soft: #eceafb;
  --wt-green: #2e7d5b;
  --wt-green-soft: #e4f0e9;
  --wt-amber: #b4772e;
  --wt-red: #b23a2e;
  --wt-chip: #f1e9db;
  --wt-chip-ink: #7a6e5b;
  --wt-rail: #e1d5c1;
}

.spin { animation: wt-spin 1s linear infinite; }
@keyframes wt-spin { to { transform: rotate(360deg); } }

/* Understood */
.understood {
  border: 1px solid var(--wt-line-2);
  border-left: 3px solid var(--wt-terra);
  border-radius: 12px;
  background: var(--wt-paper);
  padding: 14px 16px;
  margin: 0 0 18px;
}
.u-ey {
  font-family: var(--wt-mono);
  font-size: 10px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--wt-terra);
  font-weight: 600;
  margin-bottom: 7px;
  display: flex;
  align-items: center;
  gap: 7px;
}
.u-txt { font-family: var(--wt-serif); font-size: 14.5px; margin-bottom: 11px; }
.plan { display: flex; flex-direction: column; gap: 6px; margin: 0 0 11px; }
.ptask { display: flex; align-items: center; gap: 9px; font-size: 13px; }
.ptask .box {
  width: 15px; height: 15px; border-radius: 5px;
  border: 1.5px solid var(--wt-line-2);
  display: grid; place-items: center; font-size: 9px; flex: none;
}
.ptask.done .box { background: var(--wt-green); border-color: var(--wt-green); color: #fff; }
.ptask.now .box { border-color: var(--wt-terra); }
.ptask.now { color: var(--wt-terra-deep); }
.ptask.todo { color: var(--wt-ink-3); }
.u-skills {
  display: flex; align-items: center; gap: 7px; flex-wrap: wrap;
  border-top: 1px dashed var(--wt-line); padding-top: 10px;
  font-size: 11.5px; color: var(--wt-ink-3);
}
.sk {
  display: inline-flex; align-items: center; gap: 5px;
  font-family: var(--wt-mono); font-size: 10.5px; color: var(--wt-violet);
  background: var(--wt-violet-soft); border: 1px solid var(--wt-line-2);
  border-radius: 16px; padding: 2px 9px;
}

/* context chips */
.chips { display: flex; gap: 6px; flex-wrap: wrap; margin: 0 0 12px; }
.chip {
  font-family: var(--wt-mono); font-size: 10px; color: var(--wt-chip-ink);
  background: var(--wt-chip); border: 1px solid var(--wt-line-2);
  border-radius: 16px; padding: 2px 9px;
}

/* trace */
.trace { position: relative; padding-left: 24px; }
.trace::before {
  content: ''; position: absolute; left: 6px; top: 6px; bottom: 8px;
  width: 2px; background: var(--wt-rail);
}
.step { position: relative; margin: 0 0 6px; }
.node {
  position: absolute; left: -24px; top: 5px; width: 13px; height: 13px;
  border-radius: 50%; background: var(--wt-terra);
  border: 2.5px solid var(--wt-bg); box-shadow: 0 0 0 1px var(--wt-terra);
}
.node.violet { background: var(--wt-violet); box-shadow: 0 0 0 1px var(--wt-violet); }
.node.green { background: var(--wt-green); box-shadow: 0 0 0 1px var(--wt-green); }
.node.amber { background: var(--wt-amber); box-shadow: 0 0 0 1px var(--wt-amber); }
.node.answer {
  background: var(--wt-terra-deep); width: 15px; height: 15px; left: -25px;
  box-shadow: 0 0 0 1px var(--wt-terra-deep);
}
.node.live { animation: wt-pulse 1.3s infinite; }
@keyframes wt-pulse {
  0%, 100% { box-shadow: 0 0 0 1px var(--wt-terra), 0 0 0 4px transparent; }
  50% { box-shadow: 0 0 0 1px var(--wt-terra), 0 0 0 5px var(--wt-terra-soft); }
}
.srow { display: flex; align-items: center; gap: 9px; padding: 5px 0; }
.srow .ic { width: 17px; height: 17px; opacity: 0.85; flex: none; }
.srow .lbl { font-size: 14px; font-weight: 500; }
.tag {
  font-family: var(--wt-mono); font-size: 10px; color: var(--wt-chip-ink);
  background: var(--wt-chip); border: 1px solid var(--wt-line-2);
  border-radius: 6px; padding: 1px 6px;
}
.sk-inline {
  display: inline-flex; align-items: center; gap: 4px;
  font-family: var(--wt-mono); font-size: 10px; color: var(--wt-violet);
  background: var(--wt-violet-soft); border: 1px solid var(--wt-line-2);
  border-radius: 6px; padding: 1px 6px;
}
.srow .meta {
  margin-left: auto; font-family: var(--wt-mono); font-size: 10.5px;
  color: var(--wt-ink-3); white-space: nowrap;
}
.srow .meta.green { color: var(--wt-green); }
.srow .meta.live { color: var(--wt-terra); }
.detail {
  font-size: 12.5px; color: var(--wt-ink-2); margin: -1px 0 3px 26px;
  font-family: var(--wt-mono);
}
.detail.err { color: var(--wt-red); }

/* subagents */
.subs { margin: 2px 0 7px 8px; padding-left: 16px; border-left: 1.5px solid var(--wt-line-2); }
.sub { display: flex; align-items: center; gap: 8px; padding: 4px 0; font-size: 12.5px; flex-wrap: wrap; }
.av2 {
  width: 19px; height: 19px; border-radius: 6px; display: grid; place-items: center;
  font-size: 9px; font-weight: 700; font-family: var(--wt-mono); color: #fff; flex: none;
  background: var(--wt-violet);
}
.sub .who { font-weight: 600; }
.sub .dsc { color: var(--wt-ink-2); }
.sub .st { margin-left: auto; font-family: var(--wt-mono); font-size: 10px; color: var(--wt-green); }
.sub .st.run { color: var(--wt-terra); }
.mini-sk {
  font-family: var(--wt-mono); font-size: 9.5px; color: var(--wt-violet);
  background: var(--wt-violet-soft); border-radius: 12px; padding: 1px 6px;
}

/* inline output — single .out-h header, no double chrome */
.out {
  margin: 3px 0 15px; border: 1px solid var(--wt-line-2); border-radius: 12px;
  background: var(--wt-paper); overflow: hidden;
}
.out-h {
  display: flex; align-items: center; gap: 8px; padding: 8px 13px;
  border-bottom: 1px solid var(--wt-line); font-size: 12px;
}
.out-h .ott { font-family: var(--wt-serif); font-weight: 600; font-size: 13.5px; }
.scrollx { overflow-x: auto; }
table.data { border-collapse: collapse; width: 100%; font-size: 12px; }
table.data th {
  font-family: var(--wt-mono); font-size: 9.5px; text-transform: uppercase;
  color: var(--wt-ink-3); text-align: left; padding: 7px 13px;
  background: var(--wt-tan-3); font-weight: 600; white-space: nowrap;
}
table.data td { padding: 6px 13px; border-top: 1px solid var(--wt-line); white-space: nowrap; }
table.data td.num { text-align: right; font-family: var(--wt-mono); font-variant-numeric: tabular-nums; }
.chart { padding: 16px 14px 10px; }
.bars { display: flex; align-items: flex-end; gap: 16px; height: 110px; padding: 0 4px; }
.bar { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; }
.bar .v {
  font-size: 11px; font-family: var(--wt-mono); color: var(--wt-ink-2);
  margin-bottom: 5px; font-variant-numeric: tabular-nums;
}
.bar .col { width: 100%; border-radius: 6px 6px 0 0; background: linear-gradient(var(--wt-tan-2), var(--wt-line-2)); }
.bar.lead .col { background: linear-gradient(var(--wt-terra), var(--wt-terra-deep)); }
.bar .cap { font-size: 10.5px; color: var(--wt-ink-2); margin-top: 6px; }
.produced { display: flex; align-items: center; gap: 11px; padding: 11px 13px; }
.produced .bi {
  width: 34px; height: 34px; border-radius: 9px; background: var(--wt-terra-soft);
  display: grid; place-items: center; flex: none; color: var(--wt-terra-deep);
}
.produced .nm { font-weight: 600; font-family: var(--wt-serif); font-size: 13px; }
.produced .mt { font-size: 11px; color: var(--wt-ink-3); }
.produced .dl {
  margin-left: auto; font-family: var(--wt-mono); font-size: 10.5px; color: var(--wt-terra);
  border: 1px solid var(--wt-line-2); border-radius: 8px; padding: 5px 10px; cursor: pointer;
  text-decoration: none;
}
.decision { padding: 12px 14px; display: flex; gap: 12px; align-items: flex-start; }
.dlvl {
  font-family: var(--wt-mono); font-size: 9.5px; text-transform: uppercase;
  padding: 3px 8px; border-radius: 6px; flex: none; margin-top: 1px;
}
.dlvl.act { background: var(--wt-terra-soft); color: var(--wt-terra-deep); }
.dlvl.watch { background: var(--wt-green-soft); color: var(--wt-green); }
.dlvl.hold { background: var(--wt-tan-3); color: var(--wt-ink-2); }
.decision .dtxt { font-size: 13px; }
.brief { padding: 13px 15px; font-family: var(--wt-serif); font-size: 13.5px; line-height: 1.55; }

/* approval gate */
.gate {
  border: 1px solid var(--wt-terra); border-radius: 12px; background: var(--wt-terra-soft);
  padding: 12px 15px; margin: 3px 0 15px;
}
.gate .gt {
  display: inline-flex; align-items: center; gap: 5px;
  font-family: var(--wt-mono); font-size: 10px; text-transform: uppercase;
  letter-spacing: 0.06em; color: var(--wt-terra-deep); font-weight: 600; margin-bottom: 6px;
}
.gate .gq { font-size: 13.5px; font-family: var(--wt-serif); margin-bottom: 11px; }
.gate .btns { display: flex; gap: 8px; }
.gate .btns button {
  font-size: 12.5px; border-radius: 9px; padding: 6px 15px; cursor: pointer;
  border: 1px solid var(--wt-line-2);
}
.gate .btns button:disabled { opacity: 0.5; cursor: default; }
.gate .allow { background: var(--wt-terra); color: #fff; border-color: var(--wt-terra); font-weight: 600; }
.gate .deny { background: var(--wt-paper); color: var(--wt-ink-2); }

/* answer */
.answer { font-family: var(--wt-serif); font-size: 15px; line-height: 1.6; margin: 4px 0 6px; white-space: pre-wrap; }

.wt-empty { font-size: 13px; color: var(--wt-ink-3); padding: 8px 2px; }
</style>
