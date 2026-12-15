import { ref } from "vue";

/** 左侧插画背景与右侧登录区的分栏比例 */
export type LoginPanelAlign = "left" | "center" | "right";

/**
 * 登录页布局：插画在左、表单在右。
 * 原框架提供 left/center/right 演示切换，本系统不需要该入口，固定为 right。
 */
export function useLoginPanelAlign() {
  const panelAlign = ref<LoginPanelAlign>("right");
  return { panelAlign };
}
