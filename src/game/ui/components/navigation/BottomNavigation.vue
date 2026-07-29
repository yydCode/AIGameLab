<script setup lang="ts">
import { BookOpenText, House, UserRound, Waypoints } from '@lucide/vue'

const entries = [
  { to: '/house', label: '掌家', icon: House },
  { to: '/people', label: '识人', icon: UserRound },
  { to: '/causality', label: '追因', icon: Waypoints },
  { to: '/chronicle', label: '修史', icon: BookOpenText },
] as const
</script>

<template>
  <nav class="bottom-navigation" aria-label="家主事务">
    <RouterLink
      v-for="entry in entries"
      :key="entry.to"
      :to="entry.to"
      class="bottom-navigation__item"
    >
      <component :is="entry.icon" :size="22" :stroke-width="1.8" aria-hidden="true" />
      <span>{{ entry.label }}</span>
    </RouterLink>
  </nav>
</template>
