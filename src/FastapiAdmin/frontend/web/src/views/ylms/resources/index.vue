<!-- 服务资源 -->
<template>
  <YlmsPage
    title="服务资源"
    icon="ri:team-line"
    desc="服务商资质 · 护理员证书与排班 · 信用评价（FR-06 / FR-14 / FR-18）"
    page-key="resources"
  >
    <template #actions>
      <ElButton size="small" @click="credentialVisible = true">资质到期核查</ElButton>
      <ElButton size="small" type="primary" :icon="Plus" @click="providerFormVisible = true">
        新增服务商
      </ElButton>
    </template>

    <div class="ylms-grid-2">
      <YlmsCard title="签约服务商" icon="ri:building-4-line">
        <template #extra>
          <span class="ylms-tiny">共 {{ ylms.providers.length }} 家 · 护理员 560 人</span>
        </template>
        <ElTable
          :data="ylms.providers"
          size="small"
          row-key="id"
          highlight-current-row
          @current-change="onProviderChange"
        >
          <ElTableColumn label="服务商" min-width="168">
            <template #default="{ row }">
              <div class="ylms-name">{{ row.name }}</div>
              <div class="ylms-faint">{{ row.license }}</div>
            </template>
          </ElTableColumn>
          <ElTableColumn prop="scope" label="服务范围" min-width="132">
            <template #default="{ row }"><span class="ylms-tiny">{{ row.scope }}</span></template>
          </ElTableColumn>
          <ElTableColumn prop="staff" label="护理员" width="70" align="right" />
          <ElTableColumn label="准时率" width="80" align="right">
            <template #default="{ row }">
              <span :class="row.ontime < 0.92 ? 'text-(--el-color-warning)' : 'text-(--el-color-success)'">
                {{ (row.ontime * 100).toFixed(1) }}%
              </span>
            </template>
          </ElTableColumn>
          <ElTableColumn label="信用分" width="72" align="right">
            <template #default="{ row }"><b>{{ row.credit }}</b></template>
          </ElTableColumn>
          <ElTableColumn label="状态" width="76">
            <template #default="{ row }">
              <FaStatusTag :type="row.status === '正常' ? 'success' : 'warning'" :label="row.status" size="small" />
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" width="66" fixed="right">
            <template #default="{ row }">
              <ElButton link type="primary" size="small" @click.stop="selectedId = row.id">明细</ElButton>
            </template>
          </ElTableColumn>
        </ElTable>
      </YlmsCard>

      <div class="ylms-stack">
        <YlmsCard v-if="selected" :title="selected.name" icon="ri:shield-star-line">
          <template #extra>
            <FaStatusTag
              :type="selected.status === '正常' ? 'success' : 'warning'"
              :label="selected.status"
              size="small"
            />
          </template>
          <div class="grid grid-cols-2 gap-x-4">
            <YlmsKv label="信用分" :value="`${selected.credit} / 100`" />
            <YlmsKv label="评级" :value="`${selected.rating} ★`" />
            <YlmsKv label="准时率" :value="`${(selected.ontime * 100).toFixed(1)}%`" />
            <YlmsKv label="投诉" :value="`${selected.complaints} 件`" />
          </div>

          <h4 class="mt-3 mb-2 text-sm font-semibold">季度信用构成（{{ selected.quarter }}）</h4>
          <YlmsRank
            :rows="[
              { name: '准时率 40%', value: selected.score.ontime, text: String(selected.score.ontime) },
              { name: '服务评价 40%', value: selected.score.quality, text: String(selected.score.quality) },
              {
                name: '投诉率 20%',
                value: selected.score.complaint,
                text: String(selected.score.complaint),
                tone: selected.score.complaint < 75 ? 'warning' : '',
              },
            ]"
          />

          <div class="mt-4 flex gap-2">
            <ElButton size="small" @click="creditDetailVisible = true">评分明细</ElButton>
            <ElButton size="small" @click="appealVisible = true">申诉处理</ElButton>
            <ElButton size="small" @click="router.push('/ylms/settle')">结算单</ElButton>
          </div>
        </YlmsCard>

        <YlmsCard title="护理员排班" icon="ri:calendar-schedule-line">
          <template #extra>
            <span class="ylms-tiny">在岗 {{ onDutyCount }} 人</span>
          </template>
          <ElTable :data="ylms.caregivers" size="small" row-key="id">
            <ElTableColumn label="护理员" width="86" fixed="left">
              <template #default="{ row }"><span class="ylms-name">{{ row.name }}</span></template>
            </ElTableColumn>
            <ElTableColumn prop="cert" label="证书" min-width="132">
              <template #default="{ row }"><span class="ylms-tiny">{{ row.cert }}</span></template>
            </ElTableColumn>
            <ElTableColumn label="技能" min-width="116">
              <template #default="{ row }"><span class="ylms-tiny">{{ row.skills.join(" / ") }}</span></template>
            </ElTableColumn>
            <ElTableColumn prop="today" label="今日" width="58" align="right" />
            <ElTableColumn label="状态" width="70">
              <template #default="{ row }">
                <FaStatusTag
                  :type="row.status === '在岗' ? 'success' : 'info'"
                  :label="row.status"
                  size="small"
                />
              </template>
            </ElTableColumn>
            <ElTableColumn label="操作" width="66" fixed="right">
              <template #default="{ row }">
                <ElButton link type="primary" size="small" @click="openCaregiver(row.id)">档案</ElButton>
              </template>
            </ElTableColumn>
          </ElTable>
        </YlmsCard>
      </div>
    </div>

    <YlmsNote tone="info">
      派单四维加权：距离 40% · 资质匹配 30% · 信用分 20% · 排班余量 10%；独居重度失能老人额外加权优先。
    </YlmsNote>

    <CreditDetail v-model="creditDetailVisible" :provider-id="selectedId" @appeal="creditDetailVisible = false; appealVisible = true" />
    <CreditAppeal v-model="appealVisible" :provider-id="selectedId" />
    <CaregiverDetail v-model="caregiverVisible" :caregiver-id="activeCaregiver" />
    <ProviderForm v-model="providerFormVisible" />
    <CredentialCheck v-model="credentialVisible" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { Plus } from "@element-plus/icons-vue";
import { ylms } from "../shared/store";
import type { Provider } from "../data/seed";
import CreditDetail from "./modals/credit-detail.vue";
import CreditAppeal from "./modals/credit-appeal.vue";
import CaregiverDetail from "./modals/caregiver-detail.vue";
import ProviderForm from "./modals/provider-form.vue";
import CredentialCheck from "./modals/credential-check.vue";

defineOptions({ name: "YlmsResources" });

const router = useRouter();
const selectedId = ref("PV-01");
const selected = computed(() => ylms.providers.find((p) => p.id === selectedId.value));

function onProviderChange(row: Provider | null) {
  if (row) selectedId.value = row.id;
}
const onDutyCount = computed(() => ylms.caregivers.filter((c) => c.status === "在岗").length);

const creditDetailVisible = ref(false);
const appealVisible = ref(false);
const caregiverVisible = ref(false);
const activeCaregiver = ref<string>();
const providerFormVisible = ref(false);
const credentialVisible = ref(false);

function openCaregiver(id: string) {
  activeCaregiver.value = id;
  caregiverVisible.value = true;
}
</script>
