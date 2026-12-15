<!-- 居家养老管理端 · 页面外壳：页头 + 角色切换 + 权限拦截 -->
<template>
  <div class="fa-page ylms-page">
    <div class="fa-page__body ylms-page__body">
      <section class="ylms-head">
        <div class="ylms-head__main">
          <span class="ylms-head__icon"><FaSvgIcon :icon="icon" /></span>
          <div class="min-w-0">
            <h2 class="ylms-head__title">
              {{ title }}
              <slot name="badge" />
            </h2>
            <p class="ylms-head__desc">{{ desc }}</p>
          </div>
        </div>
        <div class="ylms-head__actions">
          <slot name="actions" />
          <div class="flex flex-col items-end gap-0.5">
            <div class="flex items-center gap-2">
              <span
                :title="
                  isRemote
                    ? '数据来自后端接口（/eldercare/*）'
                    : '后端不可用时自动回落到本地示范数据'
                "
              >
                <FaStatusTag
                  :type="isRemote ? 'success' : 'info'"
                  :label="hydrating ? '连接中…' : dataSourceLabel"
                  size="small"
                />
              </span>
              <ElSelect v-model="roleModel" size="small" style="width: 136px">
                <ElOption
                  v-for="role in ROLE_LIST"
                  :key="role.value"
                  :label="role.label"
                  :value="role.value"
                >
                  <span>{{ role.label }}</span>
                  <span class="ml-2 text-xs text-g-500">{{ role.name }}</span>
                </ElOption>
              </ElSelect>
            </div>
            <span class="ylms-tiny ylms-faint" title="仅用于演示功能权限与数据权限差异，不构成真实越权入口">
              演示用角色切换 · 不改变登录态
            </span>
          </div>
        </div>
      </section>

      <template v-if="allowed">
        <slot />
      </template>

      <div v-else class="ylms-forbidden">
        <FaEmptyState
          icon="ri:lock-2-line"
          title="当前角色无访问权限"
          :description="`「${title}」要求 ${permHint}；当前角色：${currentRoleInfo.label}。系统采用功能权限与数据权限分离模型，权限变更由系统管理员发起并经双人复核。`"
          actions
          show-detail
        >
          <ElButton v-if="firstAllowedRole" type="primary" @click="roleModel = firstAllowedRole.value">
            切换为{{ firstAllowedRole.label }}
          </ElButton>
        </FaEmptyState>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  ROLE_LIST,
  ROLE_PERMISSIONS,
  currentPermissions,
  currentRole,
  currentRoleInfo,
  dataSourceLabel,
  hydrateFromBackend,
  hydrating,
  isRemote,
  rolesWithPermission,
} from "../shared/store";

defineOptions({ name: "YlmsPage" });

const props = withDefaults(
  defineProps<{
    title: string;
    desc?: string;
    icon?: string;
    /** 用于权限校验的页面 key，与 ROLE_PERMISSIONS 对应 */
    pageKey?: string;
  }>(),
  { desc: "", icon: "ri:dashboard-line", pageKey: "" }
);

/**
 * 数据水合：只在页面外壳里调用一次。
 *
 * `hydrateFromBackend` 内部有模块级 Promise 守卫，10 个页面依次挂载也只会发一轮请求；
 * 失败时它自己吞掉异常并保持 `dataSource = "seed"`，所以这里不需要 catch，也不阻塞渲染。
 */
onMounted(() => {
  void hydrateFromBackend();
});

const roleModel = computed({
  get: () => currentRole.value,
  set: (v: (typeof currentRole.value)) => {
    currentRole.value = v;
  },
});

const allowed = computed(() => !props.pageKey || currentPermissions.value.includes(props.pageKey));

/** 越权提示：按 ROLE_PERMISSIONS 动态给出应具备的角色 */
const permHint = computed(() => {
  const labels = props.pageKey ? rolesWithPermission(props.pageKey) : [];
  return labels.length ? labels.join(" / ") : "相应业务角色";
});

/** 越权时一键切到第一个有权限的角色 */
const firstAllowedRole = computed(() =>
  props.pageKey ? ROLE_LIST.find((r) => ROLE_PERMISSIONS[r.value].includes(props.pageKey!)) : undefined
);
</script>
