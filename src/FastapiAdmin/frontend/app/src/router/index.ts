/// <reference types="@uni-helper/vite-plugin-uni-pages/client" />
import { pages, subPackages } from 'virtual:uni-pages'
import { createRouter } from '@wot-ui/router'
import { useUserStore } from '@/store/userStore'

/**
 * 居家养老三端（老人 / 家属 / 护理员）为 H5 演示客户端：
 * 不依赖管理后台账号体系（业务端账号由 service 端注册），
 * 因此移动端路由不做管理端 token 守卫，避免演示时被强制跳登录页。
 */
function generateRoutes() {
  const routes = (pages as any[]).map((page) => {
    const newPath = `/${page.path}`
    return { ...page, path: newPath }
  })
  if (subPackages && subPackages.length > 0) {
    subPackages.forEach((subPackage: any) => {
      const subRoutes = subPackage.pages.map((page: any) => {
        const newPath = `/${subPackage.root}/${page.path}`
        return { ...page, path: newPath }
      })
      routes.push(...subRoutes)
    })
  }
  return routes
}

const router = createRouter({
  routes: generateRoutes(),
})

// 鉴权守卫（默认关闭）：仅当环境变量 VITE_APP_AUTH_GUARD=kf 时启用管理端登录守卫
const authGuardEnabled = import.meta.env.VITE_APP_AUTH_GUARD === 'kf'

if (authGuardEnabled) {
  router.beforeEach((to, from, next) => {
    const userStore = useUserStore()
    const isAuthPage = to.name === 'login' || to.name === 'register' || to.name === 'forget'
    if (!isAuthPage && !userStore.isLoggedIn()) {
      next({
        path: '/pages/login/index',
        navType: 'replace',
        query: to.fullPath && to.fullPath !== '/' ? { redirect: to.fullPath } : {},
      })
      return
    }
    next()
  })
}

export default router
