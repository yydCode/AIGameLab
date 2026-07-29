<script setup lang="ts">
import { RefreshCw, X } from '@lucide/vue'
import { useRegisterSW } from 'virtual:pwa-register/vue'

const { offlineReady, needRefresh, updateServiceWorker } = useRegisterSW({ immediate: true })

function close(): void {
  offlineReady.value = false
  needRefresh.value = false
}
</script>

<template>
  <aside v-if="offlineReady || needRefresh" class="update-notice" aria-live="polite">
    <div>
      <strong>{{ needRefresh ? '新版本已经备好' : '离线家谱已经备好' }}</strong>
      <p>
        {{
          needRefresh ? '完成当前操作后更新，不会打断正在写入的家史。' : '断网后仍可打开本次内容。'
        }}
      </p>
    </div>
    <button
      v-if="needRefresh"
      class="update-notice__action"
      type="button"
      @click="updateServiceWorker(true)"
    >
      <RefreshCw :size="18" aria-hidden="true" />
      更新
    </button>
    <button class="icon-button" type="button" aria-label="关闭更新提示" title="关闭" @click="close">
      <X :size="20" aria-hidden="true" />
    </button>
  </aside>
</template>
