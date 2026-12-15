<!-- 老人档案 -->
<template>
  <YlmsPage
    title="老人档案"
    icon="ri:user-heart-line"
    desc="一数一源 · 建档 + 家属住址 + 能力评估 + 补贴资格（FR-01 / FR-02 / FR-03 / FR-04）"
    page-key="elders"
  >
    <template #actions>
      <ElButton size="small" @click="importVisible = true">批量导入</ElButton>
      <ElButton size="small" @click="assessListVisible = true">评估管理</ElButton>
      <ElButton size="small" type="primary" :icon="Plus" @click="formVisible = true">新增档案</ElButton>
    </template>

    <div class="ylms-grid-4">
      <YlmsStat label="建档总数" :value="'126,000'" unit="人" detail="覆盖率" note="100%" />
      <YlmsStat label="失能 / 半失能" :value="'8,600'" unit="人" detail="重度" note="1,240 人" />
      <YlmsStat label="独居 / 空巢" :value="'24,000'" unit="人" detail="告警风险放大因子" />
      <YlmsStat label="评估到期（30 天内）" :value="318" unit="人" detail="含 2 人已逾期" tone="danger" />
    </div>

    <div class="ylms-card">
      <div class="ylms-card__body flex flex-wrap items-center gap-3">
        <ElRadioGroup v-model="filter" size="small">
          <ElRadioButton value="all">全部</ElRadioButton>
          <ElRadioButton value="独居">独居老人</ElRadioButton>
          <ElRadioButton value="失能">失能 / 半失能</ElRadioButton>
          <ElRadioButton value="待评估">待评估 / 已到期</ElRadioButton>
        </ElRadioGroup>
        <span class="ml-auto ylms-tiny">
          示范数据 {{ list.length }} 条（生产环境 12.6 万条，按社区网格隔离）
        </span>
      </div>
    </div>

    <div class="ylms-card">
      <div class="ylms-card__body ylms-card__body--flush">
        <ElTable :data="list" row-key="id" size="small">
          <ElTableColumn label="老人" min-width="128">
            <template #default="{ row }">
              <div class="ylms-name">{{ row.name }}</div>
              <div class="ylms-faint">{{ row.gender === "F" ? "女" : "男" }} · {{ row.age }} 岁</div>
            </template>
          </ElTableColumn>
          <ElTableColumn label="档案号" width="106">
            <template #default="{ row }"><span class="ylms-tiny">{{ row.id.slice(-8) }}</span></template>
          </ElTableColumn>
          <ElTableColumn prop="living" label="居住方式" width="96">
            <template #default="{ row }"><span class="ylms-tiny">{{ row.living }}</span></template>
          </ElTableColumn>
          <ElTableColumn label="能力等级" width="94">
            <template #default="{ row }">
              <FaStatusTag :type="abilityType(row.ability)" :label="abilityText(row.ability)" size="small" />
            </template>
          </ElTableColumn>
          <ElTableColumn label="补贴类型" min-width="118">
            <template #default="{ row }">
              <span class="ylms-tiny">{{ row.subsidy }}</span>
              <div v-if="row.subsidyAmt" class="ylms-faint">{{ money0(row.subsidyAmt) }}/月</div>
            </template>
          </ElTableColumn>
          <ElTableColumn label="社区 / 网格" min-width="126">
            <template #default="{ row }">
              <span class="ylms-tiny">{{ row.street }}</span>
              <div class="ylms-faint">{{ row.community }}</div>
            </template>
          </ElTableColumn>
          <ElTableColumn label="复评到期" width="106">
            <template #default="{ row }">
              <span :class="row.overdue ? 'text-(--el-color-danger)' : 'ylms-tiny'">
                {{ row.nextAssess }}{{ row.overdue ? " · 已逾期" : "" }}
              </span>
            </template>
          </ElTableColumn>
          <ElTableColumn label="状态" width="82">
            <template #default="{ row }">
              <FaStatusTag
                :type="row.status === '在服务' ? 'success' : 'warning'"
                :label="row.status"
                size="small"
              />
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" width="108" fixed="right">
            <template #default="{ row }">
              <ElButton link type="primary" size="small" @click="openDetail(row.id)">档案</ElButton>
              <ElButton link type="primary" size="small" @click="openAssess(row.id)">评估</ElButton>
            </template>
          </ElTableColumn>
        </ElTable>
      </div>
    </div>

    <YlmsNote tone="info">
      建档须由网格员双人核对；身份证号与健康信息加密存储、界面脱敏，导出需双审批与水印（NFR-05 / FR-16）。
    </YlmsNote>

    <ElderDetail
      v-model="detailVisible"
      :elder-id="activeId"
      @edit="detailVisible = false; formVisible = true"
      @family="detailVisible = false; familyVisible = true"
      @subsidy="detailVisible = false; subsidyVisible = true"
      @assess="detailVisible = false; openAssess($event)"
    />
    <ElderForm v-model="formVisible" :elder-id="activeId" />
    <FamilyManage v-model="familyVisible" :elder-id="activeId" />
    <AssessForm v-model="assessVisible" :elder-id="activeId" />
    <AssessList v-model="assessListVisible" />
    <SubsidyApply v-model="subsidyVisible" :elder-id="activeId" />
    <ImportElder v-model="importVisible" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { Plus } from "@element-plus/icons-vue";
import { abilityText, abilityType, money0, ylms } from "../shared/store";
import ElderDetail from "./modals/elder-detail.vue";
import ElderForm from "./modals/elder-form.vue";
import FamilyManage from "./modals/family-manage.vue";
import AssessForm from "./modals/assess-form.vue";
import AssessList from "./modals/assess-list.vue";
import SubsidyApply from "./modals/subsidy-apply.vue";
import ImportElder from "./modals/import-elder.vue";

defineOptions({ name: "YlmsElders" });

const filter = ref("all");
const list = computed(() =>
  ylms.elders.filter((e) => {
    if (filter.value === "独居") return e.living === "独居";
    if (filter.value === "失能") return e.ability >= 2;
    if (filter.value === "待评估") return e.status === "待评估" || e.overdue;
    return true;
  })
);

const activeId = ref("310113000001");
const detailVisible = ref(false);
const formVisible = ref(false);
const familyVisible = ref(false);
const assessVisible = ref(false);
const assessListVisible = ref(false);
const subsidyVisible = ref(false);
const importVisible = ref(false);

function openDetail(id: string) {
  activeId.value = id;
  detailVisible.value = true;
}

function openAssess(id: string) {
  activeId.value = id;
  assessVisible.value = true;
}
</script>
