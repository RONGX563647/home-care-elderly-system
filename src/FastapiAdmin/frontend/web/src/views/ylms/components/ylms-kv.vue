<!-- 居家养老管理端 · 键值行 -->
<template>
  <div class="ylms-kv">
    <span class="ylms-kv__k">{{ label }}</span>
    <span class="ylms-kv__v"><slot>{{ value }}</slot></span>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsKv" });

withDefaults(defineProps<{ label: string; value?: string | number }>(), { value: "—" });
</script>
