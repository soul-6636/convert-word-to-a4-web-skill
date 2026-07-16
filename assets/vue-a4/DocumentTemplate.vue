<script setup>
import { computed } from 'vue';

const props = defineProps({
  title: {
    type: String,
    default: '__TITLE__'
  },
  pages: {
    type: Array,
    default: () => []
  },
  value: {
    type: Function,
    default: (name, fallback = `【${name}】`) => fallback
  },
  valueClass: {
    type: Function,
    default: () => 'word-a4-missing-value'
  }
});

const resolvedPages = computed(() => (
  props.pages.length
    ? props.pages
    : Array.from({ length: __PAGE_COUNT__ }, (_, index) => ({
        id: `page-${index + 1}`,
        orientation: 'portrait'
      }))
));
</script>

<template>
  <section class="word-a4-root" data-print="content">
    <article
      v-for="(page, index) in resolvedPages"
      :key="page.id || index"
      class="word-a4-page"
      :class="{ 'word-a4-page--landscape': page.orientation === 'landscape' }"
      data-print="page"
      :data-page="index + 1"
    >
      <header class="word-a4-page__header">{{ title }}</header>
      <div class="word-a4-page__content">
        <slot
          name="page"
          :page="page"
          :index="index"
          :value="value"
          :value-class="valueClass"
        >
          <h1>{{ title }}</h1>
          <p class="word-a4-missing-value">第 {{ index + 1 }} 页：根据 layout-spec.json 重建内容。</p>
        </slot>
      </div>
      <footer class="word-a4-page__footer">第 {{ index + 1 }} 页 / 共 {{ resolvedPages.length }} 页</footer>
    </article>
  </section>
</template>

<style src="./styles.css"></style>

