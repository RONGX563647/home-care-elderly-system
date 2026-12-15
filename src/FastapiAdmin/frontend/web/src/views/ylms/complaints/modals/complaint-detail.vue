<!-- 投诉详情与处置 -->
<template>
  <FaDialog v-model="visible" title="投诉详情与处置" size="md" form-mode="detail" confirm-text="关闭">
    <template v-if="complaint && elder">
      <div class="ylms-profile">
        <span class="ylms-profile__avatar is-amber">{{ elder.name.slice(0, 1) }}</span>
        <div class="ylms-profile__body">
          <div class="ylms-profile__title">
            {{ elder.name }} · {{ elder.age }} 岁 · {{ elder.living }}
            <FaStatusTag :type="statusType(complaint.status)" :label="complaint.status" size="small" />
          </div>
          <div class="ylms-profile__sub">相关工单 {{ complaint.orderId }} · {{ complaint.time }}</div>
        </div>
      </div>

      <div class="mt-3">
        <YlmsKv label="投诉类型" :value="complaint.type" />
        <YlmsKv label="投诉内容" :value="complaint.content" />
        <YlmsKv label="服务商" :value="providerName(complaint.provider)" />
        <YlmsKv label="处理人" :value="complaint.owner" />
        <YlmsKv v-if="complaint.reply" label="处理结果" :value="complaint.reply" />
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">五段留痕</h4>
      <div class="ylms-trace">
        <div class="ylms-trace__item">
          <span class="ylms-trace__dot" />
          <div class="ylms-trace__body">
            <div class="ylms-trace__name">受理</div>
            <div class="ylms-trace__desc">客服工单系统录入</div>
          </div>
          <span class="ylms-trace__time">{{ complaint.time }}</span>
        </div>
        <div class="ylms-trace__item">
          <span class="ylms-trace__dot" />
          <div class="ylms-trace__body">
            <div class="ylms-trace__name">定级</div>
            <div class="ylms-trace__desc">{{ complaint.level }} · 分配 {{ complaint.owner }}</div>
          </div>
          <span class="ylms-trace__time">+8min</span>
        </div>
        <div class="ylms-trace__item" :class="{ 'is-now': complaint.status === '处理中' }">
          <span class="ylms-trace__dot" />
          <div class="ylms-trace__body">
            <div class="ylms-trace__name">处置</div>
            <div class="ylms-trace__desc">{{ complaint.reply || "正在核实服务轨迹与定位" }}</div>
          </div>
          <span class="ylms-trace__time">—</span>
        </div>
        <div class="ylms-trace__item">
          <span class="ylms-trace__dot" />
          <div class="ylms-trace__body">
            <div class="ylms-trace__name">回访</div>
            <div class="ylms-trace__desc">{{ complaint.visit || "待回访" }}</div>
          </div>
          <span class="ylms-trace__time">—</span>
        </div>
        <div class="ylms-trace__item">
          <span class="ylms-trace__dot" />
          <div class="ylms-trace__body">
            <div class="ylms-trace__name">归档</div>
            <div class="ylms-trace__desc">纳入服务商季度评分</div>
          </div>
          <span class="ylms-trace__time">—</span>
        </div>
      </div>

      <template v-if="complaint.status === '处理中'">
        <h4 class="mt-3 mb-2 text-sm font-semibold">处理动作</h4>
        <ElRow :gutter="12">
          <ElCol :span="12">
            <div class="mb-1 text-xs text-g-500">定级</div>
            <ElSelect v-model="level" class="w-full">
              <ElOption label="一般" value="一般" />
              <ElOption label="较重" value="较重" />
              <ElOption label="重大" value="重大" />
            </ElSelect>
          </ElCol>
          <ElCol :span="12">
            <div class="mb-1 text-xs text-g-500">是否成立</div>
            <ElSelect v-model="valid" class="w-full">
              <ElOption label="成立" value="成立" />
              <ElOption label="部分成立" value="部分成立" />
              <ElOption label="不成立" value="不成立" />
            </ElSelect>
          </ElCol>
        </ElRow>
        <div class="mt-3">
          <div class="mb-1 text-xs text-g-500">处理意见</div>
          <ElInput v-model="reply" type="textarea" :rows="2" placeholder="如：经查签到定位与服务照片不一致…" />
        </div>
      </template>
    </template>
    <template #footer>
      <div v-if="complaint?.status === '处理中'" class="flex justify-end gap-2">
        <ElButton @click="visible = false">稍后</ElButton>
        <ElButton @click="notifyProvider">通知服务商</ElButton>
        <ElButton type="primary" @click="submit">处置完成</ElButton>
      </div>
      <div v-else class="flex justify-end gap-2">
        <ElButton @click="visit">回访记录</ElButton>
        <ElButton type="primary" @click="visible = false">关闭</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { logAudit, persist, providerName, statusType, ylms } from "../../shared/store";

defineOptions({ name: "YlmsComplaintDetail" });

const props = defineProps<{ modelValue: boolean; complaintId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: [] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const complaint = computed(() => ylms.complaints.find((c) => c.id === props.complaintId));
const elder = computed(() => ylms.elders.find((e) => e.id === complaint.value?.elderId));

const level = ref("一般");
const valid = ref("成立");
const reply = ref("");

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    level.value = complaint.value?.level ?? "一般";
    valid.value = "成立";
    reply.value = "";
  }
);

function notifyProvider() {
  ElMessage.success("已通知服务商提交说明");
}

function submit() {
  if (!complaint.value) return;
  complaint.value.status = "已完成";
  complaint.value.reply =
    reply.value || "已核实：服务时长不足，服务商补做一次服务并扣 2 分";
  complaint.value.visit = "待 24h 内回访";
  logAudit({
    actor: "监管员 陈静",
    action: "投诉处理",
    target: complaint.value.id,
    detail: `${complaint.value.type} · ${complaint.value.level} · ${valid.value}：${complaint.value.reply.slice(0, 40)}`,
  });
  persist();
  visible.value = false;
  emit("done");
}

function visit() {
  ElMessage.success("已生成回访记录");
}
</script>
