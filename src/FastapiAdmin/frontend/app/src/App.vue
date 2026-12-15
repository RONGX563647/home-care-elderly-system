<script setup lang="ts">
onLaunch(() => {
  // 后端可用且已登录时，用真实接口数据水合本地演示仓库；
  // 无 token / 后端未启动时静默返回，页面继续使用 localStorage 种子数据。
  // 采用动态导入：避免 App 创建阶段提前求值 ylms/store（其中会读 uni storage）。
  void import('@/ylms').then(({ hydrate }) => hydrate())
})
</script>

<style lang="scss">
/* 全局样式按职责拆分：
   - theme.scss：玻璃水滴渐变主题变量（6 套主题色）
   - base.scss：页面容器 / 暗色背景等基础全局样式
   页面级样式（登录表单输入框、滑块等）保留在各页面 scoped 内 */
@import './styles/brand-tokens.generated.scss';
@import './styles/brand-dark.generated.scss';
@import './styles/theme.scss';
@import './styles/base.scss';
/* 居家养老业务域视觉系统（老人端 / 家属端 / 护理员端共用） */
@import './styles/ylms.scss';
</style>
