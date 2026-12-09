<script setup lang="ts">
/** Line-art illustrations in the Amlaki style (skyline strokes use currentColor; set colour with a text-* class). */
withDefaults(defineProps<{ name: 'skyline' | 'empty' }>(), {})
</script>

<template>
  <!-- Skyline: a modern portfolio — towers, a glass tower, mid-rise blocks and a growth line -->
  <svg v-if="name === 'skyline'" viewBox="0 0 360 170" fill="none" stroke="currentColor" stroke-linecap="round"
    stroke-linejoin="round" aria-hidden="true">
    <!-- growth line -->
    <g stroke-width="1.6" opacity=".9">
      <path d="M232 40l26-12 22 8 34-22" />
      <circle cx="232" cy="40" r="2.6" /><circle cx="258" cy="28" r="2.6" /><circle cx="280" cy="36" r="2.6" />
      <circle cx="314" cy="14" r="3.4" />
    </g>
    <!-- tower A -->
    <g stroke-width="1.6">
      <path d="M30 160V46h44v114" /><path d="M52 46V32" /><path d="M46 32h12" />
      <path v-for="y in [58, 72, 86, 100, 114, 128]" :key="y" :d="`M38 ${y}h6M49 ${y}h6M60 ${y}h6`" opacity=".65" />
    </g>
    <!-- glass tower B -->
    <g stroke-width="1.6">
      <path d="M86 160V38l46-18v140" />
      <path d="M101 160V33M116 160V27" opacity=".55" />
      <path d="M86 70l46-14M86 104l46-14M86 138l46-14" opacity=".35" />
    </g>
    <!-- mid-rise C -->
    <g stroke-width="1.6">
      <path d="M144 160V78h70v82" /><path d="M140 78h78" />
      <path v-for="y in [94, 110, 126]" :key="y" :d="`M144 ${y}h70`" opacity=".4" />
      <rect v-for="x in [152, 170, 188]" :key="x" :x="x" y="98" width="10" height="8" rx="1" opacity=".7" />
      <path d="M170 160v-20h18v20" />
    </g>
    <!-- tower D -->
    <g stroke-width="1.6">
      <path d="M226 160V64h38v96" />
      <rect v-for="(r, i) in [[233, 74], [249, 74], [233, 92], [249, 92], [233, 110], [249, 110], [233, 128], [249, 128]]" :key="i"
        :x="r[0]" :y="r[1]" width="9" height="11" rx="1.5" opacity=".65" />
    </g>
    <!-- low block E + tree -->
    <g stroke-width="1.6">
      <path d="M278 160v-50h56v50" />
      <rect x="286" y="120" width="16" height="14" rx="1.5" opacity=".7" /><rect x="310" y="120" width="16" height="14" rx="1.5" opacity=".7" />
      <path d="M300 160v-14h12v14" />
      <circle cx="346" cy="136" r="9" opacity=".8" /><path d="M346 145v15" />
    </g>
    <!-- ground -->
    <path d="M6 160h350" stroke-width="1.8" />
    <path d="M16 166h130M190 166h160" stroke-width="1" opacity=".45" stroke-dasharray="2 5" />
  </svg>

  <!-- Empty: a blank record card with a building badge -->
  <svg v-else viewBox="0 0 120 96" fill="none" aria-hidden="true">
    <ellipse cx="60" cy="88" rx="38" ry="4.5" fill="#e6eaf2" />
    <circle cx="60" cy="46" r="38" fill="#eef3ff" />
    <rect x="31" y="20" width="58" height="62" rx="9" fill="#fff" stroke="#d3d9e4" stroke-width="1.6" />
    <rect x="39" y="29" width="16" height="16" rx="4.5" fill="#2457e6" />
    <rect x="42.5" y="36" width="3" height="6" rx=".8" fill="#fff" fill-opacity=".7" />
    <rect x="47" y="33" width="3" height="9" rx=".8" fill="#fff" />
    <rect x="60" y="31" width="22" height="4" rx="2" fill="#dde2ea" />
    <rect x="60" y="39" width="14" height="3.5" rx="1.75" fill="#e9edf3" />
    <rect x="39" y="53" width="43" height="3.5" rx="1.75" fill="#e9edf3" />
    <rect x="39" y="61" width="35" height="3.5" rx="1.75" fill="#e9edf3" />
    <rect x="39" y="69" width="24" height="3.5" rx="1.75" fill="#e9edf3" />
    <circle cx="90" cy="24" r="9" fill="#2fc6ee" />
    <path d="M90 20v8M86 24h8" stroke="#fff" stroke-width="2" stroke-linecap="round" />
    <circle cx="22" cy="34" r="3" fill="#dce6fe" />
    <circle cx="101" cy="62" r="2.2" fill="#a9e9fb" />
  </svg>
</template>
