<script setup lang="ts">
import { RouterView } from 'vue-router'

import { useGameController } from '@/game/application/game-controller'
import BottomNavigation from '@/game/ui/components/navigation/BottomNavigation.vue'

const game = useGameController()
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="brand-lockup" aria-label="世家：百年因果">
        <span class="brand-mark" aria-hidden="true">世</span>
        <span>
          <strong>世家</strong>
          <small>百年因果</small>
        </span>
      </div>
      <div class="lineage-status" aria-live="polite">
        <span>{{ game.isFounded.value ? '第一代 · 开谱之年' : '家谱未立' }}</span>
        <strong>
          {{ game.isFounded.value ? game.state.value.yearLabel : '河东' }}
          <b v-if="game.isFounded.value">银 {{ game.state.value.resources.silver }}</b>
        </strong>
      </div>
    </header>

    <main id="main-content" class="app-main">
      <RouterView v-slot="{ Component, route }">
        <Transition name="screen" mode="out-in">
          <component :is="Component" :key="route.name" />
        </Transition>
      </RouterView>
    </main>

    <BottomNavigation />
  </div>
</template>
