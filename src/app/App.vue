<script setup lang="ts">
import { provide } from 'vue'

import PwaUpdatePrompt from '@/app/pwa/PwaUpdatePrompt.vue'
import { createGameController, gameControllerKey } from '@/game/application/game-controller'
import GameShell from '@/game/ui/layouts/GameShell.vue'

provide(gameControllerKey, createGameController())
</script>

<template>
  <GameShell />
  <PwaUpdatePrompt />
</template>
