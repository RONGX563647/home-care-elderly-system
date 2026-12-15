<!-- 老人档案详情 -->
<template>
  <FaDialog v-model="visible" title="老人档案详情" size="lg" form-mode="detail" confirm-text="关闭">
    <template v-if="elder">
      <div class="ylms-profile">
        <span class="ylms-profile__avatar">{{ elder.name.slice(0, 1) }}</span>
        <div class="ylms-profile__body">
          <div class="ylms-profile__title">
            {{ elder.name }} · {{ elder.gender === "F" ? "女" : "男" }} · {{ elder.age }} 岁
            <FaStatusTag :type="abilityType(elder.ability)" :label="abilityText(elder.ability)" size="small" />
            <ElTag size="small" type="info" effect="plain">{{ elder.living }}</ElTag>
            <ElTag size="small" type="primary" effect="plain">{{ elder.subsidy }}</ElTag>
          </div>
          <div class="ylms-profile__sub">{{ elder.addr }}</div>
        </div>
      </div>

      <div class="ylms-grid-2 mt-3" style="align-items: start">
        <div>
          <h4 class="mb-1 text-sm font-semibold">基本信息</h4>
          <YlmsKv label="联系电话" :value="elder.phone" />
          <YlmsKv label="身份证号" value="3101**********5521（加密存储）" />
          <YlmsKv label="主要供养者" :value="elder.supporter" />
          <YlmsKv label="居住方式" :value="elder.living" />
          <YlmsKv label="主监护人" :value="`${elder.family}（${elder.familyPhone}）`" />
          <YlmsKv label="智能设备" :value="elder.device" />
          <YlmsKv label="档案状态" :value="elder.status" />

          <h4 class="mt-3 mb-1 text-sm font-semibold">补贴与评估</h4>
          <YlmsKv label="补贴类型" :value="`${elder.subsidy} · ${money0(elder.subsidyAmt)}/月`" />
          <YlmsKv label="最近评估" :value="`${elder.lastAssess}（王静）`" />
          <YlmsKv label="复评到期">
            <span :class="elder.overdue ? 'text-(--el-color-danger)' : ''">
              {{ elder.nextAssess }}{{ elder.overdue ? " · 已逾期" : "" }}
            </span>
          </YlmsKv>
        </div>

        <div>
          <h4 class="mb-1 text-sm font-semibold">近期工单</h4>
          <div v-if="orders.length" class="ylms-check">
            <div v-for="o in orders.slice(0, 5)" :key="o.id" class="ylms-check__row">
              <span class="ylms-check__mark">{{ o.status.slice(0, 1) }}</span>
              <span class="ylms-check__text">
                {{ itemName(o.itemId) }}
                <small>{{ o.id }} · {{ o.plan }} · {{ money(o.amount) }}</small>
              </span>
              <span class="ylms-check__state">{{ o.status }}</span>
            </div>
          </div>
          <p v-else class="ylms-faint">暂无工单</p>

          <h4 class="mt-3 mb-1 text-sm font-semibold">补贴台账</h4>
          <div v-if="subsidies.length" class="ylms-check">
            <div v-for="s in subsidies" :key="s.id" class="ylms-check__row is-ok">
              <span class="ylms-check__mark">✓</span>
              <span class="ylms-check__text">
                {{ s.month }} · {{ s.type }}
                <small>已核销 {{ money0(s.used) }} / {{ money0(s.amount) }}</small>
              </span>
              <span class="ylms-check__state">{{ s.status }}</span>
            </div>
          </div>
          <p v-else class="ylms-faint">暂无补贴记录</p>

          <h4 class="mt-3 mb-1 text-sm font-semibold">家属与紧急联系人</h4>
          <div class="ylms-check">
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">主</span>
              <span class="ylms-check__text">{{ elder.family }}　{{ elder.familyPhone }}</span>
              <span class="ylms-check__state">已授权代办</span>
            </div>
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">2</span>
              <span class="ylms-check__text">周敏（网格员）　021-6xxx 8800</span>
              <span class="ylms-check__state">紧急联系</span>
            </div>
          </div>
        </div>
      </div>

      <YlmsNote v-if="elder.overdue" class="mt-3" tone="danger">
        评估已到期，服务包与补贴等级需复评后更新；系统已生成待办。
      </YlmsNote>
    </template>
    <template #footer>
      <div class="flex flex-wrap justify-end gap-2">
        <ElButton @click="elder && emit('edit', elder.id)">编辑档案</ElButton>
        <ElButton @click="elder && emit('family', elder.id)">家属与住址</ElButton>
        <ElButton @click="elder && emit('subsidy', elder.id)">补贴申请</ElButton>
        <ElButton type="primary" @click="elder && emit('assess', elder.id)">发起评估</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { abilityText, abilityType, itemName, money, money0, ylms } from "../../shared/store";

defineOptions({ name: "YlmsElderDetail" });

const props = defineProps<{ modelValue: boolean; elderId?: string }>();
const emit = defineEmits<{
  "update:modelValue": [v: boolean];
  edit: [id: string];
  family: [id: string];
  subsidy: [id: string];
  assess: [id: string];
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const elder = computed(() => ylms.elders.find((e) => e.id === props.elderId));
const orders = computed(() => ylms.orders.filter((o) => o.elderId === props.elderId));
const subsidies = computed(() => ylms.subsidies.filter((s) => s.elderId === props.elderId));
</script>
