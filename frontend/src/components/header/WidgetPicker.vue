<script setup>
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
} from "vue";
import { Check, LayoutGrid, RotateCcw } from "lucide-vue-next";

const props = defineProps({
  widgets: { type: Array, default: () => [] },
  visible: { type: Object, default: () => ({}) },
});

const emit = defineEmits(["change"]);

const open = ref(false);
const root = ref(null);
const panel = ref(null);
const position = ref({
  top: 0,
  bottom: null,
  left: 0,
  width: 248,
  maxHeight: 360,
});

const activeCount = computed(
  () => props.widgets.filter((widget) => isVisible(widget.key)).length
);

const panelStyle = computed(() => ({
  top: position.value.top == null ? "auto" : `${position.value.top}px`,
  bottom:
    position.value.bottom == null ? "auto" : `${position.value.bottom}px`,
  left: `${position.value.left}px`,
  width: `${position.value.width}px`,
  maxHeight: `${position.value.maxHeight}px`,
}));

function isVisible(key) {
  return props.visible[key] !== false;
}

function toggle(key) {
  emit("change", { ...props.visible, [key]: !isVisible(key) });
}

function showAll() {
  emit(
    "change",
    Object.fromEntries(props.widgets.map((widget) => [widget.key, true]))
  );
}

function updatePosition() {
  if (!root.value) {
    return;
  }

  const rect = root.value.getBoundingClientRect();
  const width = Math.min(260, window.innerWidth - 24);
  const left = Math.min(
    Math.max(12, rect.right - width),
    Math.max(12, window.innerWidth - width - 12)
  );
  const spaceBelow = window.innerHeight - rect.bottom - 16;
  const spaceAbove = rect.top - 16;
  const openUp = spaceBelow < 220 && spaceAbove > spaceBelow;

  position.value = {
    top: openUp ? null : rect.bottom + 6,
    bottom: openUp ? window.innerHeight - rect.top + 6 : null,
    left,
    width,
    maxHeight: Math.max(160, openUp ? spaceAbove : spaceBelow),
  };
}

function togglePanel() {
  open.value = !open.value;
}

function onDocumentClick(event) {
  const target = event.target;

  if (
    (root.value && root.value.contains(target)) ||
    (panel.value && panel.value.contains(target))
  ) {
    return;
  }

  open.value = false;
}

function onKeydown(event) {
  if (event.key === "Escape") {
    open.value = false;
  }
}

watch(open, async (value) => {
  if (value) {
    await nextTick();
    updatePosition();
    window.addEventListener("resize", updatePosition);
    window.addEventListener("scroll", updatePosition, true);
  } else {
    window.removeEventListener("resize", updatePosition);
    window.removeEventListener("scroll", updatePosition, true);
  }
});

onMounted(() => {
  document.addEventListener("click", onDocumentClick);
  document.addEventListener("keydown", onKeydown);
});

onBeforeUnmount(() => {
  document.removeEventListener("click", onDocumentClick);
  document.removeEventListener("keydown", onKeydown);
  window.removeEventListener("resize", updatePosition);
  window.removeEventListener("scroll", updatePosition, true);
});
</script>

<template>
  <div ref="root" class="widget-picker">
    <button
      type="button"
      class="dashboard-button dashboard-button--secondary widget-picker-button"
      :aria-expanded="open"
      aria-haspopup="true"
      @click="togglePanel"
    >
      <LayoutGrid :size="14" />
      Widgets
      <span class="widget-picker-count">{{ activeCount }}/{{ widgets.length }}</span>
    </button>

    <Teleport to="body">
      <div
        v-if="open"
        ref="panel"
        class="widget-picker-panel"
        role="menu"
        :style="panelStyle"
      >
        <div class="widget-picker-head">
          <div>
            <strong>Customise widgets</strong>
            <p>Choose what appears on this dashboard.</p>
          </div>
          <button type="button" class="widget-picker-reset" @click="showAll">
            <RotateCcw :size="12" />
            Show all
          </button>
        </div>

        <ul class="widget-picker-list">
          <li v-for="widget in widgets" :key="widget.key">
            <label class="widget-picker-item">
              <input
                type="checkbox"
                :checked="isVisible(widget.key)"
                @change="toggle(widget.key)"
              />
              <span class="widget-picker-box"><Check :size="11" /></span>
              <span>{{ widget.label }}</span>
            </label>
          </li>
        </ul>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.widget-picker {
  position: relative;
  display: inline-flex;
  flex-shrink: 0;
}

.widget-picker-button {
  white-space: nowrap;
}

.widget-picker-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 16px;
  padding: 0 5px;
  color: var(--text-muted, #78809b);
  font-size: 10px;
  font-weight: 700;
  background: var(--subtle-fg, #f1f4fb);
  border-radius: 999px;
}

.widget-picker-panel {
  position: fixed;
  z-index: 99999;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  padding: 12px;
  overflow: hidden;
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e1e6f2);
  border-radius: 12px;
  box-shadow: 0 18px 48px rgb(15 23 42 / 22%);
}

.widget-picker-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border-color, #e1e6f2);
}

.widget-picker-head strong {
  display: block;
  color: var(--text-color, #17153c);
  font-size: 12px;
}

.widget-picker-head p {
  margin: 2px 0 0;
  color: var(--text-muted, #78809b);
  font-size: 10px;
  line-height: 1.35;
}

.widget-picker-reset {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  gap: 4px;
  padding: 4px 7px;
  color: #6040c5;
  font-size: 10px;
  font-weight: 650;
  background: var(--subtle-fg, #f1f4fb);
  border: 0;
  border-radius: 6px;
  cursor: pointer;
}

.widget-picker-reset:hover {
  color: #ffffff;
  background: linear-gradient(90deg, #493b91, #c43f9d);
}

.widget-picker-list {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 2px;
  min-height: 0;
  padding: 8px 0 0;
  margin: 0;
  overflow-y: auto;
  list-style: none;
}

.widget-picker-item {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 7px 8px;
  color: var(--text-color, #333333);
  font-size: 12px;
  border-radius: 7px;
  cursor: pointer;
}

.widget-picker-item:hover {
  background: var(--subtle-fg, #f1f4fb);
}

.widget-picker-item input {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  opacity: 0;
}

.widget-picker-box {
  display: inline-flex;
  flex: 0 0 16px;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  color: transparent;
  background: var(--card-bg, #ffffff);
  border: 1.5px solid var(--border-color, #cbd5e1);
  border-radius: 4px;
  transition: all 0.12s ease;
}

.widget-picker-item input:checked + .widget-picker-box {
  color: #ffffff;
  background: linear-gradient(135deg, #493b91, #c43f9d);
  border-color: #493b91;
}

.widget-picker-item input:focus-visible + .widget-picker-box {
  outline: 2px solid #6040c5;
  outline-offset: 2px;
}

html[data-theme="dark"] .widget-picker-panel {
  border-color: rgb(255 255 255 / 14%);
  box-shadow: 0 18px 48px rgb(0 0 0 / 60%);
}

@media (max-width: 1240px) {
  .widget-picker {
    grid-column: span 2;
    width: 100%;
  }

  .widget-picker-button {
    width: 100%;
  }
}
</style>
