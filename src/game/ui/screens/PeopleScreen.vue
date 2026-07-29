<script setup lang="ts">
import { computed, ref } from 'vue'
import { ChevronRight } from '@lucide/vue'

import { useGameController } from '@/game/application/game-controller'
import { contentRegistry } from '@/game/content/registry'
import PageNavigator from '@/game/ui/components/navigation/PageNavigator.vue'

const game = useGameController()
const currentPage = ref(1)
const people = computed(() =>
  game.isFounded.value
    ? [
        {
          id: contentRegistry.founder.id,
          name: contentRegistry.founder.name,
          role: contentRegistry.founder.role,
          age: contentRegistry.founder.age,
          disposition: contentRegistry.founder.disposition,
        },
      ]
    : [],
)
</script>

<template>
  <article class="screen">
    <header class="screen-heading">
      <p>家中诸人</p>
      <h1>识人</h1>
    </header>

    <section
      v-if="game.isFounded.value"
      class="person-list game-stage"
      aria-labelledby="family-members-title"
    >
      <div class="section-title-row">
        <h2 id="family-members-title">本家一代</h2>
        <span>{{ people.length }} 人</span>
      </div>
      <button v-for="person in people" :key="person.id" type="button" class="person-row">
        <span class="portrait-monogram" aria-hidden="true">沈</span>
        <span>
          <strong>{{ person.name }}</strong>
          <small>{{ person.role }} · {{ person.age }} 岁</small>
          <em>{{ person.disposition }}</em>
        </span>
        <ChevronRight :size="20" aria-hidden="true" />
      </button>
      <PageNavigator
        label="人物名录"
        :current-page="currentPage"
        :total-pages="1"
        @change="currentPage = $event"
      />
    </section>

    <section v-else class="empty-state">
      <span class="empty-state__mark" aria-hidden="true">谱</span>
      <h2>家谱尚未落笔</h2>
      <p>先定下这一家的起点，族中人物才会在谱上有名。</p>
      <RouterLink to="/house">返回掌家</RouterLink>
    </section>
  </article>
</template>
