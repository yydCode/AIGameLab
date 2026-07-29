<script setup lang="ts">
import { computed, ref } from 'vue'

import { useGameController } from '@/game/application/game-controller'
import PageNavigator from '@/game/ui/components/navigation/PageNavigator.vue'

const game = useGameController()
const currentPage = ref(1)
const pages = computed(() =>
  game.isFounded.value
    ? [
        {
          label: '前因',
          title: '一纸新契',
          text: '沈砚在河东立下家谱，十二亩薄田由此成为家业的第一块根基。',
        },
        {
          label: '余波',
          title: '田契待议',
          text: '这份田契已经写入家史，日后的经营、声望与家人选择都会回到这里。',
        },
      ]
    : [{ label: '线索', title: '尚无可追之因', text: '家谱落笔后，重要选择会留下可追索的线索。' }],
)
const page = computed(() => pages.value[currentPage.value - 1]!)
</script>

<template>
  <article class="screen causality-screen">
    <header class="screen-heading">
      <p>前因与余波</p>
      <h1>追因</h1>
    </header>

    <section
      class="causal-thread game-stage"
      :class="{ 'causal-thread--active': game.isFounded.value }"
    >
      <span class="causal-thread__line" aria-hidden="true"></span>
      <div>
        <small
          >{{ game.isFounded.value ? game.state.value.yearLabel : '尚无年代' }} ·
          {{ page.label }}</small
        >
        <h2>{{ page.title }}</h2>
        <p>{{ page.text }}</p>
      </div>
      <PageNavigator
        label="因果线索"
        :current-page="currentPage"
        :total-pages="pages.length"
        @change="currentPage = $event"
      />
    </section>
  </article>
</template>
