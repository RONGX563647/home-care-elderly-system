<!-- 居家养老管理端 · 卡片容器 -->
<template>
  <section class="ylms-card">
    <header v-if="title || $slots.extra" class="ylms-card__head">
      <h3 class="ylms-card__title">
        <FaSvgIcon v-if="icon" :icon="icon" class="text-sm text-theme" />
        {{ title }}
      </h3>
      <div class="ylms-card__extra">
        <slot name="extra" />
      </div>
    </header>
    <div class="ylms-card__body" :class="{ 'ylms-card__body--flush': flush }">
      <slot />
    </div>
    <footer v-if="$slots.footer" class="ylms-card__head border-t border-b-0">
      <slot name="footer" />
    </footer>
  </section>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsCard" });

withDefaults(defineProps<{ title?: string; icon?: string; flush?: boolean }>(), {
  title: "",
  icon: "",
  flush: false,
});
</script>
