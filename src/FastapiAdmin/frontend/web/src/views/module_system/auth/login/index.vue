<!-- 登录页：顶栏固定；仅插画列与表单区随布局切换 -->
<template>
  <div class="login-page-root flex h-screen w-full flex-col overflow-hidden" :style="loginBgStyle">
    <FaLoginCenterBackdrop v-if="panelAlign === 'center'" viewport-fixed />
    <FaAuthTopBar />

    <div
      class="login-auth-split relative z-1 flex min-h-0 flex-1 overflow-hidden"
      :class="`login-auth-split--${panelAlign}`"
    >
      <div
        v-if="panelAlign !== 'center'"
        class="login-auth-split__col login-auth-split__col--illustration"
      >
        <FaLoginLeftView hide-top-branding />
      </div>

      <div
        class="login-auth-split__col login-auth-split__col--form login-page-panel relative flex min-h-0 min-w-0 flex-col"
        :class="panelAlign === 'center' ? 'bg-transparent' : 'bg-(--fa-canvas)'"
      >
        <div
          class="login-page-panel__main relative z-1 flex min-h-0 flex-1 flex-col overflow-hidden px-5 pb-2 pt-14 md:px-10 md:pt-18"
        >
          <ElScrollbar>
            <div
              class="login-page-panel__scroll pb-6"
              :class="panelAlign === 'center' && 'login-page-panel__scroll--centered'"
            >
              <div
                class="login-panel-align-row flex w-full items-center justify-center max-sm:min-h-0"
                :class="
                  panelAlign === 'center'
                    ? 'min-h-0 flex-1 py-4'
                    : 'min-h-[min(720px,calc(100vh-13rem))]'
                "
              >
                <div class="auth-right-wrap">
                  <div class="form">
                    <div class="form-intro">
                      <h3 class="title">{{ panelTitle }}</h3>
                      <p class="sub-title">{{ panelSubTitle }}</p>
                    </div>

                    <template v-if="authPanel === 'login'">
                      <FaLoginAccountForm
                        ref="accountFormRef"
                        v-model:is-passing="isPassing"
                        v-model:is-click-pass="isClickPass"
                        v-model:login-form="loginForm"
                        :rules="rules"
                        :captcha-state="captchaState"
                        :code-loading="codeLoading"
                        :demo-account-key="demoAccountKey"
                        :accounts="accounts"
                        :form-key="formKey"
                        :is-dark="isDark"
                        :drag-verify-text-color="dragVerifyTextColor"
                        :loading="loading"
                        @submit="handleSubmit"
                        @setup-account="setupAccount"
                        @get-captcha="getCaptcha"
                        @forget="setAuthPanel('forget')"
                        @slider-pass="handleSliderPass"
                        @request-puzzle="handlePuzzleRequest"
                      />
                    </template>

                    <FaLoginForgetPanel
                      v-else
                      ref="forgetPanelRef"
                      v-model:forget-form="forgetForm"
                      :forget-rules="forgetRules"
                      :form-key="formKey"
                      :forget-loading="forgetLoading"
                      @submit="submitForget"
                      @to-login="setAuthPanel('login')"
                    />
                  </div>
                </div>
              </div>
            </div>
          </ElScrollbar>
        </div>

        <footer
          class="login-page-footer login-page-footer--pinned shrink-0 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3"
          :class="panelAlign === 'center' && 'login-page-footer--floating-layout'"
        >
          <div class="login-footer-text text-sm">
            <div class="login-footer-row">
              <a
                v-if="copyright"
                :href="configStore.configData?.git_code?.config_value?.trim() || undefined"
                :target="configStore.configData?.git_code?.config_value?.trim() ? '_blank' : undefined"
                rel="noopener noreferrer"
                class="login-page-footer__link"
              >
                {{ copyright }}
              </a>
            </div>
            <template v-if="footerLinks.length">
              <span class="login-page-footer__sep login-page-footer-sep-center">|</span>
              <div class="login-footer-row">
                <template v-for="(item, idx) in footerLinks" :key="item.key">
                  <span v-if="idx > 0" class="login-page-footer__sep">|</span>
                  <a
                    :href="item.href"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="login-page-footer__link"
                  >
                    {{ item.label }}
                  </a>
                </template>
                <template v-if="configStore.configData?.keep_record?.config_value">
                  <span class="login-page-footer__sep">|</span>
                  <span class="login-page-footer__record">
                    {{ configStore.configData.keep_record.config_value }}
                  </span>
                </template>
              </div>
            </template>
          </div>
        </footer>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { LocationQuery, RouteLocationRaw } from "vue-router";
import AuthAPI, { type CaptchaInfo, type LoginFormData } from "@/api/module_system/auth";

import UserAPI, { type ForgetPasswordForm } from "@/api/module_system/user";
import { useConfigStore, useAppStore, useSettingsStore, useUserStore } from "@stores";
import { HttpError } from "@utils";
import type { FormRules } from "element-plus";
import type { Account, AccountKey } from "./types";
import { useLoginPanelAlign } from "./components/composables/useLoginPanelAlign";
import type FaLoginAccountForm from "./components/forms/FaLoginAccountForm.vue";
import type FaLoginForgetPanel from "./components/panels/FaLoginForgetPanel.vue";

defineOptions({ name: "Login" });

/** 仅保留账号登录与忘记密码；手机号 / 扫码 / 第三方 / 注册入口属框架演示功能，本系统不使用 */
type AuthPanel = "login" | "forget";

const configStore = useConfigStore();
const settingStore = useSettingsStore();
const appStore = useAppStore();
const { isDark } = storeToRefs(settingStore);
const { t, locale } = useI18n();

const { panelAlign } = useLoginPanelAlign();

const authPanel = ref<AuthPanel>("login");

const panelTitle = computed(() =>
  authPanel.value === "forget" ? t("login.resetPassword") : t("login.title")
);

const panelSubTitle = computed(() =>
  authPanel.value === "forget" ? t("forgetPassword.subTitle") : t("login.subTitle")
);

function setAuthPanel(panel: AuthPanel) {
  authPanel.value = panel;
  nextTick(() => {
    accountFormRef.value?.clearValidate?.();
    forgetPanelRef.value?.clearValidate?.();
  });
}

const dragVerifyTextColor = computed(() =>
  isDark.value ? "rgba(255, 255, 255, 0.45)" : "var(--fa-gray-700)"
);
const formKey = ref(0);

watch(locale, () => {
  formKey.value++;
});

watch(authPanel, (panel) => {
  if (panel !== "login") return;
  getCaptcha();
  accountFormRef.value?.resetDragVerify?.();
  isPassing.value = false;
  isClickPass.value = false;
});

const showDemoLogin = import.meta.env.VITE_APP_SHOW_DEMO_LOGIN === "true";

const accounts = computed<Account[]>(() =>
  !showDemoLogin
    ? []
    : [
        {
          key: "super",
          label: t("login.roles.super"),
          username: "super",
          password: "123456",
          roles: ["R_SUPER"],
        },
        {
          key: "admin",
          label: t("login.roles.admin"),
          username: "admin",
          password: "123456",
          roles: ["R_ADMIN"],
        },
        {
          key: "user",
          label: t("login.roles.user"),
          username: "user",
          password: "123456",
          roles: ["R_USER"],
        },
      ]
);

const demoAccountKey = ref<AccountKey>("super");
const userStore = useUserStore();
const router = useRouter();
const route = useRoute();
const isPassing = ref(false);
const isClickPass = ref(false);

const accountFormRef = ref<InstanceType<typeof FaLoginAccountForm> | null>(null);
const forgetPanelRef = ref<InstanceType<typeof FaLoginForgetPanel> | null>(null);

const loading = ref(false);
const forgetLoading = ref(false);
const codeLoading = ref(true);

const forgetForm = reactive<ForgetPasswordForm>({
  username: "",
});

const forgetRules = computed<FormRules<ForgetPasswordForm>>(() => ({
  username: [{ required: true, message: t("login.message.username.required"), trigger: "blur" }],
}));

const loginForm = reactive<LoginFormData>({
  username: "",
  password: "",
  captcha_key: "",
  remember: true,
  login_type: "PC端",
});

// —— 登录页背景 ——
const loginBgStyle = computed(() => {
  const bg = configStore.configData?.login_bg?.config_value?.trim();
  return bg
    ? { backgroundImage: `url(${bg})`, backgroundSize: "cover", backgroundPosition: "center" }
    : {};
});

/**
 * 页脚外链：只渲染后台真正配置了地址的项。
 * 本系统部署时清空了框架的 help_doc / privacy / clause，若仍按 `|| "#"`
 * 兜底渲染，页脚会出现三个点了没反应的死链。
 */
const copyright = computed(
  () => configStore.configData?.copyright?.config_value?.trim() || ""
);

const footerLinks = computed(() => {
  const items = [
    { key: "help", label: t("common.help"), href: configStore.configData?.help_doc?.config_value?.trim() },
    { key: "privacy", label: t("common.privacy"), href: configStore.configData?.privacy?.config_value?.trim() },
    { key: "clause", label: t("common.terms"), href: configStore.configData?.clause?.config_value?.trim() },
  ];
  return items.filter((item) => !!item.href);
});

const captchaState = reactive<CaptchaInfo>({
  enable: false,
  key: "",
  img_base: "",
  piece_base: "",
  piece_y: 0,
  piece_width: 55,
  piece_height: 48,
  bg_width: 320,
  bg_height: 160,
});

const rules = computed<FormRules>(() => {
  const base: FormRules = {
    username: [
      {
        required: true,
        trigger: "blur",
        message: t("login.message.username.required"),
      },
    ],
    password: [
      {
        required: true,
        trigger: "blur",
        message: t("login.message.password.required"),
      },
      {
        min: 6,
        message: t("login.message.password.min"),
        trigger: "blur",
      },
    ],
  };
  return base;
});

function setupAccount(key: AccountKey) {
  const selected = accounts.value.find((a: Account) => a.key === key);
  demoAccountKey.value = key;
  loginForm.username = selected?.username ?? "";
  loginForm.password = selected?.password ?? "";
}

const captchaRequestSeq = ref(0);
let captchaRetryTimer: ReturnType<typeof setTimeout> | undefined;

function clearCaptchaRetry() {
  if (captchaRetryTimer) {
    clearTimeout(captchaRetryTimer);
    captchaRetryTimer = undefined;
  }
}

/**
 * 获取拼图验证码。
 * onMounted / onActivated / route watch 会并发触发，只允许最新请求写入状态；
 * 网络抖动时自动重试，不能因为一次失败就把验证码永久隐藏。
 */
async function getCaptcha(attempt = 0) {
  clearCaptchaRetry();
  const seq = ++captchaRequestSeq.value;
  if (attempt === 0) codeLoading.value = true;

  try {
    const response = await AuthAPI.getCaptcha();
    if (seq !== captchaRequestSeq.value) return;
    const data = response.data.data;
    if (!data) throw new Error("验证码响应为空");

    loginForm.captcha_key = data.key;
    captchaState.img_base = data.img_base ?? "";
    captchaState.piece_base = data.piece_base ?? "";
    captchaState.piece_y = data.piece_y ?? 0;
    captchaState.piece_width = data.piece_width ?? 55;
    captchaState.piece_height = data.piece_height ?? 48;
    captchaState.bg_width = data.bg_width ?? 320;
    captchaState.bg_height = data.bg_height ?? 160;
    captchaState.enable = Boolean(data.enable);
    // 重置滑块状态
    isPassing.value = false;
    isClickPass.value = false;
  } catch {
    if (seq !== captchaRequestSeq.value) return;
    // 已有验证码时保留最后一张，避免网络抖动让 UI 直接消失
    if (attempt < 2) {
      captchaRetryTimer = setTimeout(() => getCaptcha(attempt + 1), 600 * (attempt + 1));
    } else if (!captchaState.img_base) {
      captchaState.enable = false;
      loginForm.captcha_key = "";
    }
  } finally {
    if (seq === captchaRequestSeq.value) codeLoading.value = false;
  }
}

/** 每次点击入口都换一张新题，再打开弹窗 */
async function handlePuzzleRequest() {
  await getCaptcha();
  accountFormRef.value?.openPuzzle?.();
}

/** 拼图滑块释放后交给后端校验位置 */
async function handleSliderPass(position: number) {
  if (!loginForm.captcha_key) return;
  try {
    await AuthAPI.sliderComplete(loginForm.captcha_key, position);
    isPassing.value = true;
  } catch {
    isPassing.value = false;
    accountFormRef.value?.resetDragVerify?.();
    await getCaptcha();
  }
}

function resolveRedirectTarget(query: LocationQuery): RouteLocationRaw {
  const defaultPath = "/";
  const rawRedirect = (query.redirect as string) || defaultPath;
  try {
    const resolved = router.resolve(rawRedirect);
    return {
      path: resolved.path,
      query: resolved.query,
    };
  } catch {
    return { path: defaultPath };
  }
}

onMounted(async () => {
  if (showDemoLogin) setupAccount("super");
  // 验证码与初始化配置互不依赖，并行加载，避免串行等待拖慢首屏。
  const configPromise = configStore.getConfig(true);
  getCaptcha();
  await configPromise;
  if (userStore.isLogin) {
    await router.replace(resolveRedirectTarget(route.query));
    return;
  }
});

onActivated(() => {
  if (authPanel.value !== "login") return;
  getCaptcha();
});

onBeforeUnmount(() => {
  clearCaptchaRetry();
  captchaRequestSeq.value++;
});

function retryCaptchaWhenVisible() {
  if (document.visibilityState !== "visible") return;
  if (authPanel.value !== "login") return;
  getCaptcha();
}

onMounted(() => {
  window.addEventListener("online", retryCaptchaWhenVisible);
  document.addEventListener("visibilitychange", retryCaptchaWhenVisible);
});

onBeforeUnmount(() => {
  window.removeEventListener("online", retryCaptchaWhenVisible);
  document.removeEventListener("visibilitychange", retryCaptchaWhenVisible);
});

watch(
  () => route.fullPath,
  () => {
    if (authPanel.value !== "login") return;
    getCaptcha();
  }
);

const handleSubmit = async () => {
  if (loading.value || !accountFormRef.value) return;
  loading.value = true;

  try {
    const valid = await accountFormRef.value.validate?.();
    if (!valid) return;

    if (captchaState.enable && !isPassing.value) {
      isClickPass.value = true;
      return;
    }

    await userStore.login(loginForm);
    await router.replace(resolveRedirectTarget(route.query));

    if (settingStore.showGuide) {
      appStore.showGuide(true);
    }
  } catch (error) {
    // 自增 formKey 强制重新挂载表单（滑块自动重置为初始状态）
    formKey.value++;
    await getCaptcha();
    if (!(error instanceof HttpError)) {
      console.error("[Login] Unexpected error:", error);
      ElNotification({
        title: "提示",
        message: error instanceof Error ? error.message : String(error),
        type: "error",
      });
    }
  } finally {
    loading.value = false;
  }
};

async function submitForget() {
  if (forgetLoading.value || !forgetPanelRef.value) return;
  forgetLoading.value = true;
  try {
    await forgetPanelRef.value.validate?.();
    await UserAPI.forgetPassword(forgetForm);
    forgetForm.username = "";
    setAuthPanel("login");
  } catch (error) {
    console.error("[Login] forget password:", error);
  } finally {
    forgetLoading.value = false;
  }
}
</script>
