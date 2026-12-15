<!-- 配置中心 -->
<template>
  <YlmsPage
    title="配置中心"
    icon="ri:settings-3-line"
    desc="服务项目、补贴规则、评价指标均可配置，不改代码（NFR-08）"
    page-key="config"
  >
    <template #actions>
      <ElButton size="small" @click="historyVisible = true">规则版本历史</ElButton>
      <ElButton size="small" type="primary" :icon="Plus" @click="openItem()">新增服务项目</ElButton>
    </template>

    <div class="ylms-grid-2">
      <YlmsCard :title="`服务项目目录（${ylms.items.length}）`" icon="ri:list-settings-line">
        <template #extra>
          <FaStatusTag type="primary" :label="`规则版本 ${ylms.ruleVersion}`" size="small" />
        </template>
        <ElTable :data="ylms.items" size="small" max-height="520">
          <ElTableColumn prop="name" label="项目" min-width="122">
            <template #default="{ row }"><span class="ylms-name">{{ row.name }}</span></template>
          </ElTableColumn>
          <ElTableColumn prop="cat" label="类别" width="62">
            <template #default="{ row }"><span class="ylms-tiny">{{ row.cat }}</span></template>
          </ElTableColumn>
          <ElTableColumn label="价格" width="76" align="right">
            <template #default="{ row }">{{ money(row.price) }}</template>
          </ElTableColumn>
          <ElTableColumn label="时长" width="58" align="right">
            <template #default="{ row }"><span class="ylms-tiny">{{ row.dur }} 分</span></template>
          </ElTableColumn>
          <ElTableColumn label="补贴比例" width="72" align="right">
            <template #default="{ row }">{{ Math.round(row.subRate * 100) }}%</template>
          </ElTableColumn>
          <ElTableColumn label="月封顶" width="76" align="right">
            <template #default="{ row }">
              <span class="ylms-tiny">{{ row.cap ? money(row.cap) : "—" }}</span>
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" width="56" fixed="right">
            <template #default="{ row }">
              <ElButton link type="primary" size="small" @click="openItem(row.id)">编辑</ElButton>
            </template>
          </ElTableColumn>
        </ElTable>
      </YlmsCard>

      <div class="ylms-stack">
        <YlmsCard title="补贴规则" icon="ri:money-cny-circle-line">
          <template #extra><span class="ylms-tiny">由民政制定</span></template>
          <div class="ylms-check">
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">✓</span>
              <span class="ylms-check__text">高龄津贴 · ≥80 岁 · ¥300/月</span>
              <span class="ylms-check__state">启用</span>
            </div>
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">✓</span>
              <span class="ylms-check__text">失能护理补贴 · 等级 2/3 · ¥600 / ¥900 月</span>
              <span class="ylms-check__state">启用</span>
            </div>
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">✓</span>
              <span class="ylms-check__text">政府购买服务 · 低保/特困 · ¥480/月</span>
              <span class="ylms-check__state">启用</span>
            </div>
            <div class="ylms-check__row">
              <span class="ylms-check__mark">○</span>
              <span class="ylms-check__text">共济机制 · 高成本个案由区级统筹</span>
              <span class="ylms-check__state">待评审</span>
            </div>
          </div>
          <div class="mt-3 flex gap-2">
            <ElButton size="small" @click="subsidyVisible = true">编辑规则</ElButton>
            <ElButton size="small" @click="previewVisible = true">影响预览</ElButton>
          </div>
          <YlmsNote class="mt-3" tone="info">
            补贴规则调整不触发代码变更；历史工单按其发生时的规则版本结算。
          </YlmsNote>
        </YlmsCard>

        <YlmsCard title="评价指标权重" icon="ri:scales-3-line">
          <div class="ylms-check">
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">40%</span>
              <span class="ylms-check__text">准时率（签到时间 vs 计划时间）</span>
              <span class="ylms-check__state">启用</span>
            </div>
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">40%</span>
              <span class="ylms-check__text">服务评价（老人 / 家属星级）</span>
              <span class="ylms-check__state">启用</span>
            </div>
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">20%</span>
              <span class="ylms-check__text">投诉率（成立件数 / 工单数）</span>
              <span class="ylms-check__state">启用</span>
            </div>
          </div>
          <YlmsNote class="mt-3" tone="info">
            评价规则须公示并允许申诉，避免监管中立性受质疑。
          </YlmsNote>
        </YlmsCard>

        <YlmsCard title="家属代订与适老化" icon="ri:group-line">
          <YlmsKv label="家属月度代订额度" :value="money0(ylms.familyQuota)" />
          <YlmsKv label="家属代订" :value="ylms.familyMode ? '已开启' : '已关闭'" />
          <YlmsKv label="大字模式（默认）" :value="ylms.bigMode ? '已开启' : '已关闭'" />
          <div class="mt-3 flex gap-3">
            <ElSwitch v-model="ylms.familyMode" active-text="家属代订" @change="save" />
            <ElSwitch v-model="ylms.bigMode" active-text="大字模式" @change="save" />
          </div>
        </YlmsCard>
      </div>
    </div>

    <ItemForm v-model="itemVisible" :item-id="activeItemId" @saved="afterSaved" />
    <SubsidyRule v-model="subsidyVisible" @saved="afterSaved" />
    <RulePreview v-model="previewVisible" />
    <RuleHistory v-model="historyVisible" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { Plus } from "@element-plus/icons-vue";
import { money, money0, persist, ylms } from "../shared/store";
import ItemForm from "./modals/item-form.vue";
import SubsidyRule from "./modals/subsidy-rule.vue";
import RulePreview from "./modals/rule-preview.vue";
import RuleHistory from "./modals/rule-history.vue";

defineOptions({ name: "YlmsConfig" });

const itemVisible = ref(false);
const activeItemId = ref<string>();
const subsidyVisible = ref(false);
const previewVisible = ref(false);
const historyVisible = ref(false);

function openItem(id?: string) {
  activeItemId.value = id;
  itemVisible.value = true;
}

function afterSaved(text: string) {
  ElMessage.success(text);
}

function save() {
  persist();
  ElMessage.success("配置已保存");
}
</script>
