/**
 * 移动端页面标题：导航栏标题随角色与页面切换
 *
 * uni-app 的 tab 页标题可在 onShow 中动态设置（uni.setNavigationBarTitle），
 * 这样同一组 tab 页能服务三个角色，而不用拆成三套页面。
 */
import { onShow } from '@dcloudio/uni-app'

export function useYlmsNavTitle(getTitle: string | (() => string) = '居家养老') {
  onShow(() => {
    const title = typeof getTitle === 'function' ? getTitle() : getTitle
    try {
      uni.setNavigationBarTitle({ title })
    }
    catch {
      /* H5 下个别场景无导航栏，忽略 */
    }
  })
}
