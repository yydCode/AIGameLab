<script setup lang="ts">
import { ArrowRight, Coins, Scale } from '@lucide/vue'

import { useGameController } from '@/game/application/game-controller'
import { contentRegistry } from '@/game/content/registry'

const game = useGameController()
</script>

<template>
  <article class="screen house-screen">
    <header class="screen-heading">
      <p>{{ game.isFounded.value ? '家势记录' : contentRegistry.founding.sceneLabel }}</p>
      <h1>掌家</h1>
    </header>

    <section class="founding-scene game-stage" aria-labelledby="founding-title">
      <img
        src="/images/founding-ledger.svg"
        alt="晨光下的书案上铺着家谱、田契与一方朱印"
        width="960"
        height="600"
      />
      <div class="founding-scene__copy">
        <p>{{ game.isFounded.value ? '本年议事' : contentRegistry.founding.sceneLabel }}</p>
        <h2 id="founding-title">
          {{ game.isFounded.value ? '家谱已立，第一笔家计待议' : contentRegistry.founding.title }}
        </h2>
        <p class="scene-description">
          {{
            game.isFounded.value
              ? '田契、声望与家人的选择，从这一年开始彼此牵连。'
              : contentRegistry.founding.description
          }}
        </p>
      </div>
    </section>

    <template v-if="game.isFounded.value">
      <section class="house-command-deck">
        <div class="resource-strip" aria-label="当前家势">
          <div>
            <Coins :size="20" aria-hidden="true" />
            <span>现银</span>
            <strong>{{ game.state.value.resources.silver }} 两</strong>
          </div>
          <div>
            <Scale :size="20" aria-hidden="true" />
            <span>乡望</span>
            <strong>{{ game.state.value.resources.standing }}</strong>
          </div>
        </div>

        <div class="current-matter">
          <div>
            <p>当前议题</p>
            <h2>如何安置新得的十二亩薄田</h2>
          </div>
          <span>待议</span>
        </div>
      </section>
    </template>

    <button
      v-else
      class="primary-command"
      type="button"
      :disabled="game.commandState.value.status === 'submitting'"
      @click="game.startFamily"
    >
      <span>{{
        game.commandState.value.status === 'submitting'
          ? '正在落笔'
          : contentRegistry.founding.actionLabel
      }}</span>
      <ArrowRight :size="20" aria-hidden="true" />
    </button>

    <p v-if="game.commandState.value.status === 'failed'" class="command-error" role="alert">
      家谱未能写入。错误码：{{ game.commandState.value.code }}
    </p>
  </article>
</template>
