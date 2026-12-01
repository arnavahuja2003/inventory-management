<!--
  AppSidebar: collapsible left navigation for the liquid glass theme.

  Adapt, don't paste blindly:
  - Match the project's component style (convert to `export default { setup() }`
    if that's what other components use).
  - Build `items` from the app's existing nav: same order, same labels (keep
    t('...') calls if the app uses i18n).
  - If the app already has an icon library, use it and drop the ICONS map.

  Usage in the root layout (usually App.vue):

    <div :class="['app-shell', { 'is-collapsed': collapsed }]">
      <AppSidebar v-model:collapsed="collapsed" v-model:open="mobileOpen" :items="navItems">
        <template #brand>...logo / app name...</template>
        <template #footer="{ collapsed }">...profile menu, language switcher...</template>
      </AppSidebar>
      <div class="app-main">
        <header class="app-topbar">
          <button ref="menuButton" class="btn btn-ghost icon-btn" aria-label="Open navigation"
                  :aria-expanded="mobileOpen" @click="mobileOpen = true">...menu icon...</button>
          ...app name...
        </header>
        <div class="app-toolbar">...page-level filters / search / actions...</div>
        <main class="app-content"><router-view /></main>
      </div>
    </div>

  Return focus to the menu button when the drawer closes (the sidebar can't
  see that button, so the parent does it):

    watch(mobileOpen, (isOpen) => { if (!isOpen) menuButton.value?.focus() })

  Item shape: { to: '/orders', label: 'Orders', icon: 'orders', exact?: boolean, section?: 'Insights' }
  Items with a `section` start a new labelled group when the section changes.
-->
<template>
  <!-- Backdrop for the mobile drawer -->
  <div v-if="open" class="sidebar-backdrop" aria-hidden="true" @click="close" />

  <aside
    ref="panel"
    :class="['app-sidebar', { 'is-collapsed': collapsed, 'is-open': open }]"
    aria-label="Main navigation"
  >
    <div class="sidebar-brand">
      <slot name="brand" :collapsed="collapsed" />
    </div>

    <nav class="sidebar-nav">
      <template v-for="(item, i) in items" :key="item.to">
        <div
          v-if="item.section && item.section !== items[i - 1]?.section"
          class="sidebar-section"
        >
          <span v-if="!collapsed">{{ item.section }}</span>
        </div>
        <router-link
          :to="item.to"
          custom
          v-slot="{ href, navigate, isActive, isExactActive }"
        >
          <!-- `/` must match exactly, or Home would look active on every page -->
          <a
            :href="href"
            :class="['sidebar-link', { active: item.exact || item.to === '/' ? isExactActive : isActive }]"
            :aria-current="(item.exact || item.to === '/' ? isExactActive : isActive) ? 'page' : undefined"
            :title="collapsed ? item.label : undefined"
            :aria-label="collapsed ? item.label : undefined"
            @click="navigate"
          >
            <svg class="sidebar-icon" viewBox="0 0 24 24" aria-hidden="true">
              <path :d="ICONS[item.icon] || ICONS.dot" />
            </svg>
            <span class="sidebar-label">{{ item.label }}</span>
          </a>
        </router-link>
      </template>
    </nav>

    <div class="sidebar-footer">
      <slot name="footer" :collapsed="collapsed" />
      <button
        class="sidebar-collapse"
        type="button"
        :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        :aria-expanded="!collapsed"
        @click="toggleCollapsed"
      >
        <svg class="sidebar-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path :d="collapsed ? ICONS.chevronRight : ICONS.chevronLeft" />
        </svg>
      </button>
    </div>
  </aside>
</template>

<script setup>
import { ref, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRoute } from 'vue-router'

const props = defineProps({
  items: { type: Array, required: true },
  collapsed: { type: Boolean, default: false },
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['update:collapsed', 'update:open'])

const STORAGE_KEY = 'sidebar-collapsed'
const panel = ref(null)
const route = useRoute()

// Stroke icons, 24x24, no dependency. Add more in the same style if needed.
const ICONS = {
  dashboard: 'M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z',
  inventory: 'M21 8l-9-5-9 5v8l9 5 9-5z M3 8l9 5 9-5 M12 13v8',
  orders: 'M9 3h6v3H9z M7 4.5H5V21h14V4.5h-2 M8.5 11h7 M8.5 15h5',
  finance: 'M3 7h18v12H3z M3 7l3-3h12l3 3 M16 13h2',
  trending: 'M3 17l6-6 4 4 8-8 M14 7h7v7',
  restock: 'M2 6h12v10H2z M14 9h4l3 3v4h-7 M4 18.5a2 2 0 1 0 4 0a2 2 0 1 0-4 0 M15 18.5a2 2 0 1 0 4 0a2 2 0 1 0-4 0',
  reports: 'M6 2h9l5 5v15H6z M14 2v6h6 M9 13h8 M9 17h6',
  users: 'M16 20v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M5 7a4 4 0 1 0 8 0a4 4 0 1 0-8 0 M22 20v-2a4 4 0 0 0-3-3.87 M16 3.13a4 4 0 0 1 0 7.75',
  settings: 'M4 6h16 M4 12h16 M4 18h16 M8 4v4 M16 10v4 M10 16v4',
  calendar: 'M3 5h18v16H3z M3 10h18 M8 3v4 M16 3v4',
  chat: 'M21 12a8 8 0 0 1-11.6 7.1L3 21l1.9-6.4A8 8 0 1 1 21 12z',
  search: 'M4 11a7 7 0 1 0 14 0a7 7 0 1 0-14 0 M20 20l-3.5-3.5',
  menu: 'M4 6h16 M4 12h16 M4 18h16',
  chevronLeft: 'M15 6l-6 6 6 6',
  chevronRight: 'M9 6l6 6-6 6',
  dot: 'M10 12a2 2 0 1 0 4 0a2 2 0 1 0-4 0'
}

const toggleCollapsed = () => {
  const next = !props.collapsed
  localStorage.setItem(STORAGE_KEY, next ? '1' : '0')
  emit('update:collapsed', next)
}

const close = () => emit('update:open', false)

// Close the mobile drawer whenever navigation happens
watch(() => route.fullPath, close)

// Move focus into the drawer when it opens so keyboard users land in the nav
watch(() => props.open, async (isOpen) => {
  if (isOpen) {
    await nextTick()
    panel.value?.querySelector('.sidebar-link')?.focus()
  }
})

const onKeydown = (e) => {
  if (e.key === 'Escape' && props.open) close()
}

onMounted(() => {
  // Restore the user's collapse preference
  if (localStorage.getItem(STORAGE_KEY) === '1' && !props.collapsed) {
    emit('update:collapsed', true)
  }
  window.addEventListener('keydown', onKeydown)
})
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<style scoped>
.app-sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-4) var(--space-3);
  background: var(--surface-strong);
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  border-right: 1px solid var(--glass-border);
  box-shadow: var(--glass-highlight), 1px 0 24px -12px rgba(15, 23, 42, 0.18);
  z-index: 40;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 44px;
  padding: 0 var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--glass-border-subtle);
  overflow: hidden;
  white-space: nowrap;
}

.sidebar-nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-top: var(--space-2);
  overflow-y: auto;
  overflow-x: hidden;
}

.sidebar-section {
  min-height: var(--space-6);
  padding: var(--space-4) var(--space-3) var(--space-1);
  font-size: 0.6875rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-muted);
}

.sidebar-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--text-secondary);
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  transition: background 0.15s ease, color 0.15s ease;
}
.sidebar-link:hover { background: var(--surface-sunken); color: var(--text); }

.sidebar-link.active {
  background: var(--surface-solid);
  color: var(--accent-strong);
  font-weight: 600;
  box-shadow: var(--glass-highlight), var(--shadow-sm);
}
/* Accent bar on the active item */
.sidebar-link.active::before {
  content: "";
  position: absolute;
  left: -12px;
  top: 10px;
  bottom: 10px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--accent);
}

.sidebar-icon {
  flex-shrink: 0;
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding-top: var(--space-3);
  border-top: 1px solid var(--glass-border-subtle);
}

.sidebar-collapse {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 36px;
  border: none;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
}
.sidebar-collapse:hover { background: var(--surface-sunken); color: var(--text); }

/* Collapsed: icons only */
.app-sidebar.is-collapsed { padding-left: var(--space-2); padding-right: var(--space-2); }
.app-sidebar.is-collapsed .sidebar-link { justify-content: center; padding: 0; }
.app-sidebar.is-collapsed .sidebar-label { display: none; }
.app-sidebar.is-collapsed .sidebar-link.active::before { left: -8px; }
.app-sidebar.is-collapsed .sidebar-brand { justify-content: center; padding-left: 0; padding-right: 0; }

/* Mobile: off-canvas drawer */
.sidebar-backdrop { display: none; }

@media (max-width: 1023px) {
  .app-sidebar,
  .app-sidebar.is-collapsed {
    position: fixed;
    left: 0;
    top: 0;
    width: min(300px, 85vw);
    padding: var(--space-4) var(--space-3);
    transform: translateX(-100%);
    transition: transform 0.25s var(--ease);
    border-radius: 0 var(--radius-xl) var(--radius-xl) 0;
  }
  .app-sidebar.is-open { transform: translateX(0); box-shadow: var(--shadow-lg); }
  /* The drawer always shows labels, even if desktop is collapsed */
  .app-sidebar.is-collapsed .sidebar-label { display: inline; }
  .app-sidebar.is-collapsed .sidebar-link { justify-content: flex-start; padding: 0 var(--space-3); }
  .sidebar-collapse { display: none; }

  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 35;
    background: rgba(15, 23, 42, 0.25);
    -webkit-backdrop-filter: blur(4px);
    backdrop-filter: blur(4px);
  }
}
</style>
