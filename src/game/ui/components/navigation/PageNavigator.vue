<script setup lang="ts">
import { ChevronLeft, ChevronRight } from '@lucide/vue'

const props = defineProps<{
  currentPage: number
  totalPages: number
  label: string
}>()

const emit = defineEmits<{
  change: [page: number]
}>()

function goTo(page: number) {
  if (page >= 1 && page <= props.totalPages && page !== props.currentPage) {
    emit('change', page)
  }
}
</script>

<template>
  <nav class="page-navigator" :aria-label="label">
    <button
      type="button"
      :aria-label="`${label}上一页`"
      :disabled="currentPage <= 1"
      @click="goTo(currentPage - 1)"
    >
      <ChevronLeft :size="18" aria-hidden="true" />
    </button>
    <span aria-live="polite">第 {{ currentPage }} / {{ totalPages }} 页</span>
    <button
      type="button"
      :aria-label="`${label}下一页`"
      :disabled="currentPage >= totalPages"
      @click="goTo(currentPage + 1)"
    >
      <ChevronRight :size="18" aria-hidden="true" />
    </button>
  </nav>
</template>
