<!-- 权限与审计 -->
<template>
  <YlmsPage
    title="权限与审计"
    icon="ri:shield-keyhole-line"
    desc="功能权限 + 数据权限分离 · 关键操作留痕 ≥3 年（FR-16 / NFR-06）"
    page-key="audit"
  >
    <template #actions>
      <ElButton size="small" @click="zoneVisible = true">安全域划分</ElButton>
      <ElButton size="small" type="primary" :icon="Plus" @click="grantVisible = true">
        授权管理
      </ElButton>
    </template>

    <div class="ylms-grid-2">
      <YlmsCard title="权限矩阵（功能权限）" icon="ri:table-line">
        <template #extra><span class="ylms-tiny">管 / 编 / 读 / —</span></template>
        <div class="overflow-x-auto">
          <ElTable :data="matrixRows" size="small" border style="min-width: 576px">
            <ElTableColumn prop="role" label="角色" width="92">
              <template #default="{ row }"><span class="ylms-name">{{ row.role }}</span></template>
            </ElTableColumn>
            <ElTableColumn
              v-for="m in PERM_MODULES"
              :key="m"
              :label="m"
              width="44"
              align="center"
            >
              <template #default="{ row }">
                <span
                  v-if="row[m] === '—'"
                  class="ylms-faint"
                  :title="row.role === '系统管理员' ? '—（仅审计只读）' : '无权限'"
                >
                  —
                </span>
                <FaStatusTag
                  v-else
                  :type="row[m] === '管' ? 'danger' : row[m] === '编' ? 'primary' : 'info'"
                  :label="row[m]"
                  size="small"
                />
              </template>
            </ElTableColumn>
          </ElTable>
        </div>
        <YlmsNote class="mt-3" tone="info">
          功能权限按「管 / 编 / 读」三档授予；派单、催单、改派仅调度员可执行。系统管理员仅在「配置 / 审计」
          两列拥有权限，业务列统一为「—（仅审计只读）」，且不授予任何业务数据范围。
        </YlmsNote>
      </YlmsCard>

      <div class="ylms-stack">
        <YlmsCard title="数据权限（数据范围）" icon="ri:database-2-line">
          <template #extra><span class="ylms-tiny">与功能权限分离授予</span></template>
          <div class="ylms-check">
            <div
              v-for="r in scopeRows"
              :key="r.value"
              class="ylms-check__row"
              :class="r.value === 'sysadmin' ? 'is-no' : 'is-ok'"
            >
              <span class="ylms-check__mark">{{ r.value === "sysadmin" ? "!" : "—" }}</span>
              <span class="ylms-check__text">{{ r.label }}：{{ r.scope }}</span>
              <span class="ylms-check__state">{{ r.state }}</span>
            </div>
          </div>
          <YlmsNote class="mt-3" tone="info">
            「核实」「评估」「拨款」三种职责在数据层面彼此隔离；角色切换下拉仅为演示用途，不构成真实越权入口。
          </YlmsNote>
        </YlmsCard>

        <YlmsCard title="审计日志" icon="ri:file-shield-2-line">
          <template #extra>
            <ElButton link type="primary" size="small" @click="exportVisible = true">导出 ›</ElButton>
          </template>
          <ElTable :data="auditRows" size="small" max-height="300">
            <ElTableColumn prop="time" label="时间" width="72">
              <template #default="{ row }"><span class="ylms-tiny">{{ row.time }}</span></template>
            </ElTableColumn>
            <ElTableColumn prop="user" label="操作人" width="108">
              <template #default="{ row }"><span class="ylms-tiny">{{ row.user }}</span></template>
            </ElTableColumn>
            <ElTableColumn prop="action" label="操作" width="100">
              <template #default="{ row }"><span class="ylms-tiny">{{ row.action }}</span></template>
            </ElTableColumn>
            <ElTableColumn prop="target" label="对象" min-width="112">
              <template #default="{ row }">
                <div class="ylms-tiny ylms-faint">{{ row.target }}</div>
                <div v-if="row.detail" class="ylms-tiny ylms-faint">{{ row.detail }}</div>
              </template>
            </ElTableColumn>
            <ElTableColumn label="结果" width="96">
              <template #default="{ row }">
                <FaStatusTag
                  :type="row.result === '成功' ? 'success' : 'warning'"
                  :label="row.result"
                  size="small"
                />
              </template>
            </ElTableColumn>
          </ElTable>
        </YlmsCard>
      </div>
    </div>

    <GrantRole v-model="grantVisible" />
    <SecurityZone v-model="zoneVisible" />
    <AuditExport v-model="exportVisible" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { Plus } from "@element-plus/icons-vue";
import { ROLE_LIST, auditRows, ylms } from "../shared/store";
import GrantRole from "./modals/grant-role.vue";
import SecurityZone from "./modals/security-zone.vue";
import AuditExport from "./modals/audit-export.vue";

defineOptions({ name: "YlmsAudit" });

const grantVisible = ref(false);
const zoneVisible = ref(false);
const exportVisible = ref(false);

const PERM_MODULES = ["建档", "评估", "受理", "派单", "签到", "账单", "结算", "告警", "报表", "配置", "审计"];

/**
 * 权限矩阵：仅表达「功能权限」。
 * 系统管理员不具备业务读写权限（业务列「—（仅审计只读）」），仅在「配置 / 审计」两列拥有权限。
 */
const PERM_MATRIX: Record<string, string[]> = {
  系统管理员: ["—", "—", "—", "—", "—", "—", "—", "—", "—", "管", "读"],
  调度员: ["读", "读", "管", "管", "编", "读", "读", "读", "管", "—", "—"],
  网格员: ["编", "读", "编", "—", "—", "读", "—", "读", "编", "—", "—"],
  评估员: ["读", "编", "—", "编", "编", "—", "读", "—", "—", "—", "—"],
  护理员: ["读", "读", "—", "读", "编", "—", "—", "—", "—", "—", "—"],
  民政监管: ["读", "读", "读", "读", "读", "读", "读", "读", "管", "—", "读"],
};

const matrixRows = computed(() =>
  Object.entries(PERM_MATRIX).map(([role, perms]) => {
    const row: Record<string, string> = { role };
    PERM_MODULES.forEach((m, i) => (row[m] = perms[i] ?? "—"));
    return row;
  })
);

const ROLE_STATUS: Record<string, string> = {
  dispatcher: "自动过滤",
  grid: "自动过滤",
  assessor: "自动过滤",
  supervisor: "脱敏视图",
  caregiver: "自动过滤",
  sysadmin: "无业务范围",
};

const scopeRows = computed(() =>
  ROLE_LIST.map((r) => ({
    value: r.value,
    label: r.label,
    scope: r.scope,
    state: ROLE_STATUS[r.value] ?? "自动过滤",
  }))
);
</script>
