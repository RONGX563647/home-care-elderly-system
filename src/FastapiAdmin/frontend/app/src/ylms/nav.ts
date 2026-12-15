/**
 * 移动端导航：三端 tab 与页面映射
 *
 * uni-app 的 tabBar 是静态配置（pages.config.ts），因此固定四个 tab 页：
 *   pages/index/index   首页 / 今日任务
 *   pages/work/index    工单 / 家人 / 扫码
 *   pages/subsidy/index 补贴 / 消息
 *   pages/mine/index    我的
 * 每个 tab 页按当前角色渲染不同内容，护理员端隐藏「补贴」页只保留 3 项。
 */
import type { MobileRole } from './store'

export interface YlmsTab {
  name: string
  /** tabbar 文案 */
  title: string
  icon: string
  /** 对应的 tab 页路由名 */
  routeName: string
  /** 护理员端是否显示 */
  workerHidden?: boolean
}

export const YLMS_TABS: Record<MobileRole, YlmsTab[]> = {
  elder: [
    { name: 'home', title: '首页', icon: 'home', routeName: 'home' },
    { name: 'orders', title: '工单', icon: 'list', routeName: 'work' },
    { name: 'subsidy', title: '补贴', icon: 'stamp', routeName: 'subsidy' },
    { name: 'mine', title: '我的', icon: 'user', routeName: 'mine' },
  ],
  family: [
    { name: 'home', title: '首页', icon: 'home', routeName: 'home' },
    { name: 'elder', title: '家人', icon: 'heart', routeName: 'work' },
    { name: 'msg', title: '消息', icon: 'message', routeName: 'subsidy' },
    { name: 'mine', title: '我的', icon: 'user', routeName: 'mine' },
  ],
  worker: [
    { name: 'tasks', title: '今日任务', icon: 'list', routeName: 'home' },
    { name: 'scan', title: '扫码', icon: 'scan', routeName: 'work' },
    { name: 'mine', title: '我的', icon: 'user', routeName: 'mine' },
  ],
}

/** 以 tab 页路由名反查当前 tab（用于 tabbar 高亮） */
export function tabNameByRoute(role: MobileRole, routeName: string): string {
  const tab = YLMS_TABS[role].find(t => t.routeName === routeName)
  return tab?.name ?? YLMS_TABS[role][0]!.name
}
