import { createRouter, createWebHistory } from 'vue-router'
import { setUnauthorizedHandler } from './api'
import { loadUser, store } from './store'

export const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    { path: '/login', name: 'login', component: () => import('./views/LoginView.vue'), meta: { public: true } },
    {
      path: '/',
      component: () => import('./components/AppLayout.vue'),
      children: [
        { path: '', name: 'dashboard', component: () => import('./views/DashboardView.vue') },
        { path: 'properties', name: 'properties', component: () => import('./views/properties/PropertiesView.vue') },
        { path: 'properties/new', name: 'property-new', component: () => import('./views/properties/PropertyForm.vue') },
        { path: 'properties/:id', name: 'property', component: () => import('./views/properties/PropertyDetail.vue') },
        { path: 'properties/:id/edit', name: 'property-edit', component: () => import('./views/properties/PropertyForm.vue') },
        { path: 'tenants', name: 'tenants', component: () => import('./views/tenants/TenantsView.vue') },
        { path: 'tenants/new', name: 'tenant-new', component: () => import('./views/tenants/TenantForm.vue') },
        { path: 'tenants/:id', name: 'tenant', component: () => import('./views/tenants/TenantProfile.vue') },
        { path: 'tenants/:id/edit', name: 'tenant-edit', component: () => import('./views/tenants/TenantForm.vue') },
        { path: 'contracts', name: 'contracts', component: () => import('./views/contracts/ContractsView.vue') },
        { path: 'contracts/new', name: 'contract-new', component: () => import('./views/contracts/ContractForm.vue') },
        { path: 'contracts/:id', name: 'contract', component: () => import('./views/contracts/ContractDetail.vue') },
        { path: 'contracts/:id/edit', name: 'contract-edit', component: () => import('./views/contracts/ContractForm.vue') },
        { path: 'collections', name: 'collections', component: () => import('./views/collections/CollectionsView.vue') },
        { path: 'payments/new', name: 'payment-new', component: () => import('./views/collections/PaymentForm.vue') },
        { path: 'payments/:id/receipt', name: 'receipt', component: () => import('./views/collections/ReceiptView.vue') },
        { path: 'cashflow', name: 'cashflow', component: () => import('./views/CashflowView.vue') },
        { path: 'calendar', name: 'calendar', component: () => import('./views/CalendarView.vue') },
        { path: 'reports', name: 'reports', component: () => import('./views/ReportsView.vue') },
        { path: 'settings', name: 'settings', component: () => import('./views/SettingsView.vue') },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  if (to.meta.public) return true
  if (!store.user && !(await loadUser())) return { name: 'login', query: { next: to.fullPath } }
  store.sidebarOpen = false
  return true
})

setUnauthorizedHandler(() => {
  store.user = null
  if (router.currentRoute.value.name !== 'login') router.push({ name: 'login' })
})
