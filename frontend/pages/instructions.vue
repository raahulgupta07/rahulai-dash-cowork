<template>
    <div class="bg-[#F5F6F8] h-full overflow-hidden flex flex-col">
        <div class="px-6 md:px-8 py-6 text-sm bg-[#FBFBFC] flex-1 overflow-y-auto text-[#1c1e22]">
            <div class="max-w-[1120px] mx-auto">
                <ConsoleInstructions show-header fill class="flex-1 min-h-0" />
            </div>
        </div>
    </div>
</template>

<script setup lang="ts">
import ConsoleInstructions from '~/components/ConsoleInstructions.vue'

definePageMeta({
    auth: true,
    layout: 'default'
})
</script>
