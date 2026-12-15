<!-- 居家养老管理端 · 进度排行条 -->
<template>
  <div class="ylms-rank">
    <div
      v-for="(row, index) in rows"
      :key="row.name + index"
      class="ylms-rank__row"
      :class="{ 'is-plain': !numbered }"
    >
      <span v-if="numbered" class="ylms-rank__no">{{ index + 1 }}</span>
      <span class="ylms-rank__name">{{ row.name }}</span>
      <span class="ylms-rank__track">
        <i :class="toneOf(row)" :style="{ width: `${clamp(row.value)}%` }" />
      </span>
      <span class="ylms-rank__val">{{ row.text ?? row.value + "%" }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsRank" });

type Tone = "" | "success" | "warning" | "danger";

interface RankRow {
  name: string;
  value: number;
  text?: string;
  tone?: Tone;
}

withDefaults(defineProps<{ rows: RankRow[]; numbered?: boolean }>(), { numbered: false });

const clamp = (v: number) => Math.max(0, Math.min(100, Number(v) || 0));
const toneOf = (row: RankRow) =>
  row.tone === "success"
    ? "is-success"
    : row.tone === "warning"
      ? "is-warning"
      : row.tone === "danger"
        ? "is-danger"
        : "";
</script>
