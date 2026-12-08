<script setup>
import { computed } from "vue";

const props = defineProps({
  values: { type: Array, default: () => [] },
  tone: { type: String, default: "purple" },
});

const geometry = computed(() => {
  const values = (props.values || [])
    .map((value) => Number(value))
    .filter((value) => Number.isFinite(value));

  if (values.length < 2) {
    return null;
  }

  const width = 100;
  const height = 26;
  const padding = 2;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const flat = max === min;
  const span = max - min || 1;
  const step = (width - padding * 2) / (values.length - 1);

  const points = values.map((value, index) => [
    padding + index * step,
    height -
      padding -
      (flat ? 0.5 : (value - min) / span) * (height - padding * 2),
  ]);

  const line = points
    .map(
      ([x, y], index) =>
        `${index === 0 ? "M" : "L"}${x.toFixed(2)},${y.toFixed(2)}`
    )
    .join(" ");

  const [lastX, lastY] = points[points.length - 1];
  const [firstX] = points[0];

  return {
    width,
    height,
    line,
    area: `${line} L${lastX.toFixed(2)},${height} L${firstX.toFixed(
      2
    )},${height} Z`,
    lastX,
    lastY,
  };
});
</script>

<template>
  <svg
    v-if="geometry"
    class="kpi-sparkline"
    :class="`tone-${tone}`"
    :viewBox="`0 0 ${geometry.width} ${geometry.height}`"
    preserveAspectRatio="none"
    aria-hidden="true"
  >
    <path class="kpi-sparkline-area" :d="geometry.area" />
    <path class="kpi-sparkline-line" :d="geometry.line" />
    <circle
      class="kpi-sparkline-dot"
      :cx="geometry.lastX"
      :cy="geometry.lastY"
      r="1.7"
    />
  </svg>
</template>

<style scoped>
.kpi-sparkline {
  display: block;
  width: 100%;
  height: 26px;
  overflow: visible;
  --sparkline-color: #6d28d9;
}

.kpi-sparkline-area {
  fill: var(--sparkline-color);
  opacity: 0.12;
}

.kpi-sparkline-line {
  fill: none;
  stroke: var(--sparkline-color);
  stroke-width: 1.6;
  stroke-linecap: round;
  stroke-linejoin: round;
  vector-effect: non-scaling-stroke;
}

.kpi-sparkline-dot {
  fill: var(--sparkline-color);
}

.tone-blue {
  --sparkline-color: #2563eb;
}

.tone-green {
  --sparkline-color: #059669;
}

.tone-orange {
  --sparkline-color: #c2410c;
}

.tone-red {
  --sparkline-color: #be123c;
}

.tone-teal {
  --sparkline-color: #0f766e;
}

html[data-theme="dark"] .kpi-sparkline.tone-purple {
  --sparkline-color: #c4b5fd;
}

html[data-theme="dark"] .kpi-sparkline.tone-blue {
  --sparkline-color: #93c5fd;
}

html[data-theme="dark"] .kpi-sparkline.tone-green {
  --sparkline-color: #6ee7b7;
}

html[data-theme="dark"] .kpi-sparkline.tone-orange {
  --sparkline-color: #fdba74;
}

html[data-theme="dark"] .kpi-sparkline.tone-red {
  --sparkline-color: #fda4af;
}

html[data-theme="dark"] .kpi-sparkline.tone-teal {
  --sparkline-color: #5eead4;
}
</style>
