<template>
  <div v-if="compact" class="fa-card p-5 h-[236px] flex flex-col overflow-hidden">
    <h2 class="flex items-center gap-2 text-lg font-medium">
      <span
        class="inline-flex size-6 shrink-0 items-center justify-center rounded-md bg-theme/10 text-theme"
      >
        <FaSvgIcon icon="ri:information-line" class="text-sm" />
      </span>
      关于项目
    </h2>
    <p class="mt-2 text-xs leading-5 text-g-700">
      {{ systemName }} 覆盖建档、派单、服务留痕与补贴结算全流程。
    </p>
    <p class="mt-1 text-[11px] text-g-500">居家养老 · 补贴结算 · 行业监管</p>
    <div class="grid grid-cols-2 gap-2 mt-auto">
      <button
        v-for="link in linkList"
        :key="link.label"
        type="button"
        class="flex items-center gap-1.5 min-w-0 h-8 px-2.5 text-xs rounded-md border border-line bg-g-100 text-g-700 hover:text-theme"
        @click="goPage(link.path)"
      >
        <FaSvgIcon :icon="link.icon" class="text-xs text-g-500" />
        <span class="truncate">{{ link.label }}</span>
      </button>
    </div>
  </div>
  <div v-else class="fa-card p-5 h-138 flex gap-4 overflow-hidden">
    <div class="flex flex-col flex-1 min-w-0">
      <h2 class="flex items-center gap-2 text-2xl font-medium">
        <span
          class="inline-flex size-7 shrink-0 items-center justify-center rounded-lg bg-theme/10 text-theme"
        >
          <FaSvgIcon icon="ri:information-line" class="text-base" />
        </span>
        关于项目
      </h2>
      <p class="mt-2 text-sm leading-6 text-g-700">
        {{ systemName }} 覆盖建档、派单、服务留痕与补贴结算全流程。
      </p>
      <p class="mt-1 text-xs text-g-500">居家养老 · 补贴结算 · 行业监管</p>

      <div class="flex flex-wrap gap-2 mt-4 text-xs">
        <span class="home-about-chip">老人档案</span>
        <span class="home-about-chip">工单调度</span>
        <span class="home-about-chip">预警处置</span>
        <span class="home-about-chip">补贴对账</span>
      </div>

      <div class="mt-auto pt-6">
        <p class="mb-2 text-xs font-medium tracking-[0.08em] text-g-500">项目资源</p>
        <div class="grid grid-cols-2 gap-2.5">
          <div
            v-for="link in linkList"
            :key="link.label"
            class="flex items-center gap-2 h-11 px-3.5 border border-line cursor-pointer rounded-lg text-sm bg-g-100 duration-300 hover:-translate-y-1"
            @click="goPage(link.path)"
          >
            <FaSvgIcon :icon="link.icon" class="text-sm text-g-500" />
            <span class="flex-1 truncate text-g-700">{{ link.label }}</span>
          </div>
        </div>
      </div>
    </div>

    <div
      class="home-about-visual hidden lg:flex w-68 shrink-0 items-center justify-center rounded-2xl p-3"
    >
      <img class="w-full object-contain" src="@imgs/draw/draw1.png" alt="draw1" loading="eager" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from "vue-router";
import AppConfig from "@/config";

withDefaults(defineProps<{ compact?: boolean }>(), { compact: false });

const router = useRouter();

const systemName = AppConfig.systemInfo.name;

/** 业务快捷入口（原框架的官网 / 文档 / Github / Gitee 与本系统无关，已替换为养老业务页） */
const linkList = [
  { label: "工单管理", path: "/ylms/orders", icon: "ri:file-list-3-line" },
  { label: "老人档案", path: "/ylms/elders", icon: "ri:user-heart-line" },
  { label: "结算对账", path: "/ylms/settle", icon: "ri:money-cny-circle-line" },
  { label: "统计报表", path: "/ylms/reports", icon: "ri:bar-chart-box-line" },
];

const goPage = (path: string): void => {
  router.push(path);
};
</script>

<style scoped lang="scss">
.home-about-chip {
  padding: 4px 8px;
  color: var(--el-text-color-regular);
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 999px;
}

.home-about-visual {
  background:
    radial-gradient(
      circle at 70% 20%,
      color-mix(in srgb, var(--el-color-primary) 12%, transparent),
      transparent 62%
    ),
    var(--el-fill-color-lighter);
  border: 1px solid var(--el-border-color-lighter);
}
</style>
