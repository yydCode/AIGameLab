<script setup lang="ts">
import { computed, ref } from 'vue'

import { useGameController } from '@/game/application/game-controller'
import PageNavigator from '@/game/ui/components/navigation/PageNavigator.vue'

const game = useGameController()
const currentPage = ref(1)
const entriesPerPage = 3
const totalPages = computed(() =>
  Math.max(1, Math.ceil(game.state.value.chronicle.length / entriesPerPage)),
)
const visibleEntries = computed(() => {
  const start = (currentPage.value - 1) * entriesPerPage
  return game.state.value.chronicle.slice(start, start + entriesPerPage)
})
</script>

<template>
  <article class="screen chronicle-screen">
    <header class="screen-heading">
      <p>逐年成卷</p>
      <h1>修史</h1>
    </header>

    <section v-if="game.state.value.chronicle.length" class="chronicle-stage game-stage">
      <ol class="chronicle-list">
        <li v-for="entry in visibleEntries" :key="entry.id">
          <time>{{ entry.yearLabel }}</time>
          <p>{{ entry.text }}</p>
        </li>
      </ol>
      <PageNavigator
        label="家族史册"
        :current-page="currentPage"
        :total-pages="totalPages"
        @change="currentPage = $event"
      />
    </section>

    <section v-else class="empty-state">
      <span class="empty-state__mark" aria-hidden="true">史</span>
      <h2>卷首仍是空白</h2>
      <p>家族的第一件事实发生后，史官才会在这里落下第一笔。</p>
      <RouterLink to="/house">返回掌家</RouterLink>
    </section>
  </article>
</template>
