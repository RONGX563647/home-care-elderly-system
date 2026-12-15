<!-- 新增 / 编辑老人档案 -->
<template>
  <FaDialog
    title="新增 / 编辑老人档案"
    v-model="visible"
    size="lg"
    :form-mode="isEdit ? 'update' : 'create'"
    :confirm-text="isEdit ? '保存档案' : '创建档案'"
    @confirm="submit"
  >
    <div class="flex flex-col gap-3">
      <ElSteps :active="0" simple>
        <ElStep title="基本信息" status="process" />
        <ElStep title="住址与网格" />
        <ElStep title="家属监护" />
        <ElStep title="健康与设备" />
      </ElSteps>

      <ElRow :gutter="12">
        <ElCol :span="8">
          <div class="mb-1 text-xs text-g-500">姓名 *</div>
          <ElInput v-model="form.name" placeholder="请输入姓名" />
        </ElCol>
        <ElCol :span="8">
          <div class="mb-1 text-xs text-g-500">性别</div>
          <ElSelect v-model="form.gender" class="w-full">
            <ElOption label="女" value="F" />
            <ElOption label="男" value="M" />
          </ElSelect>
        </ElCol>
        <ElCol :span="8">
          <div class="mb-1 text-xs text-g-500">出生日期 *</div>
          <ElDatePicker v-model="form.birth" type="date" value-format="YYYY-MM-DD" class="w-full" />
        </ElCol>
      </ElRow>

      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">身份证号 *（加密存储，需授权查看明文）</div>
          <ElInput v-model="form.idCard" placeholder="18 位身份证号" />
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">联系电话</div>
          <ElInput v-model="form.phone" />
        </ElCol>
      </ElRow>

      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">居住方式</div>
          <ElSelect v-model="form.living" class="w-full">
            <ElOption v-for="v in livings" :key="v" :label="v" :value="v" />
          </ElSelect>
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">主要供养者</div>
          <ElSelect v-model="form.supporter" class="w-full">
            <ElOption v-for="v in supporters" :key="v" :label="v" :value="v" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <div>
        <h4 class="mb-2 text-sm font-semibold">住址与网格</h4>
        <ElRow :gutter="12">
          <ElCol :span="8">
            <ElSelect v-model="form.street" class="w-full">
              <ElOption v-for="v in streets" :key="v" :label="v" :value="v" />
            </ElSelect>
          </ElCol>
          <ElCol :span="8">
            <ElSelect v-model="form.community" class="w-full">
              <ElOption v-for="v in communities" :key="v" :label="v" :value="v" />
            </ElSelect>
          </ElCol>
          <ElCol :span="8"><ElInput v-model="form.grid" placeholder="网格编号" /></ElCol>
        </ElRow>
        <ElInput v-model="form.addr" class="mt-2" placeholder="详细地址（门牌号）" />
      </div>

      <div>
        <h4 class="mb-2 text-sm font-semibold">家属与监护</h4>
        <ElRow :gutter="12">
          <ElCol :span="12"><ElInput v-model="form.family" placeholder="主监护人" /></ElCol>
          <ElCol :span="12"><ElInput v-model="form.familyPhone" placeholder="监护人电话" /></ElCol>
        </ElRow>
      </div>

      <div>
        <h4 class="mb-2 text-sm font-semibold">健康与设备</h4>
        <ElCheckboxGroup v-model="form.chronic" class="flex flex-wrap gap-2">
          <ElCheckbox v-for="c in chronicOptions" :key="c" :value="c" border size="small">{{ c }}</ElCheckbox>
        </ElCheckboxGroup>
        <ElSelect v-model="form.device" class="mt-2 w-full" placeholder="智能设备">
          <ElOption v-for="d in devices" :key="d" :label="d" :value="d" />
        </ElSelect>
      </div>

      <YlmsNote tone="info">
        紧急联系人与监护关系分离设置：独居老人即使有子女，也可把邻居或社区纳入联络链。
      </YlmsNote>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { ylms } from "../../shared/store";

defineOptions({ name: "YlmsElderForm" });

const props = defineProps<{ modelValue: boolean; elderId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const isEdit = computed(() => !!props.elderId);
const livings = ["独居", "与配偶同住", "与子女同住", "子女异地", "机构居住"];
const supporters = ["子女", "配偶", "社会供养"];
const streets = ["清河街道", "锦华街道", "南苑街道"];
const communities = ["幸福里社区", "锦华一社区", "锦华三社区", "南苑二社区"];
const chronicOptions = ["高血压", "糖尿病", "认知障碍", "行动不便", "心脏病"];
const devices = ["无", "SOS 按钮", "智能手环", "门磁"];

const form = reactive({
  name: "",
  gender: "F",
  birth: "1944-03-12",
  idCard: "",
  phone: "",
  living: "独居",
  supporter: "子女",
  street: "清河街道",
  community: "幸福里社区",
  grid: "G-03-012",
  addr: "",
  family: "",
  familyPhone: "",
  chronic: [] as string[],
  device: "SOS 按钮",
});

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    const elder = ylms.elders.find((e) => e.id === props.elderId);
    if (elder) {
      Object.assign(form, {
        name: elder.name,
        gender: elder.gender,
        birth: elder.birth,
        idCard: "",
        phone: elder.phone,
        living: elder.living,
        supporter: elder.supporter,
        street: elder.street,
        community: elder.community,
        grid: "G-03-012",
        addr: elder.addr,
        family: elder.family,
        familyPhone: elder.familyPhone,
        chronic: ["高血压"],
        device: elder.device === "—" ? "无" : elder.device.split(" + ")[0] || "无",
      });
    } else {
      Object.assign(form, {
        name: "",
        gender: "F",
        birth: "1944-03-12",
        idCard: "",
        phone: "",
        living: "独居",
        supporter: "子女",
        street: "清河街道",
        community: "幸福里社区",
        grid: "G-03-012",
        addr: "",
        family: "",
        familyPhone: "",
        chronic: [],
        device: "SOS 按钮",
      });
    }
  }
);

function submit() {
  if (!form.name) {
    ElMessage.warning("请填写姓名");
    return;
  }
  const elder = ylms.elders.find((e) => e.id === props.elderId);
  if (elder) {
    Object.assign(elder, {
      name: form.name,
      gender: form.gender,
      birth: form.birth,
      phone: form.phone,
      living: form.living,
      supporter: form.supporter,
      street: form.street,
      community: form.community,
      addr: form.addr,
      family: form.family,
      familyPhone: form.familyPhone,
      device: form.device,
    });
    ElMessage.success("档案已保存并同步至民政库");
  } else {
    const id = `3101130${String(ylms.elders.length + 1).padStart(5, "0")}`;
    // 按档案日期推算周岁（出生日期无效时回退为 0，由评估流程补录）
    const today = new Date(ylms.today);
    const born = new Date(form.birth);
    let age = Number.isNaN(born.getTime())
      ? 0
      : today.getFullYear() -
        born.getFullYear() -
        (today.getMonth() < born.getMonth() ||
        (today.getMonth() === born.getMonth() && today.getDate() < born.getDate())
          ? 1
          : 0);
    if (age < 0) age = 0;
    ylms.elders.push({
      id,
      name: form.name,
      gender: form.gender as "F" | "M",
      age,
      birth: form.birth,
      phone: form.phone,
      street: form.street,
      community: form.community,
      addr: form.addr,
      living: form.living,
      supporter: form.supporter,
      ability: 1,
      subsidy: "无",
      subsidyAmt: 0,
      family: form.family,
      familyPhone: form.familyPhone,
      status: "待评估",
      tag: [form.living],
      device: form.device,
      lastAssess: "—",
      nextAssess: "待评估",
    });
    ElMessage.success("档案已创建，请尽快安排首次能力评估");
  }
  visible.value = false;
}
</script>
