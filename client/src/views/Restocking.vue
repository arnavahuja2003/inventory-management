<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-row">
          <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
          <span class="budget-value">{{ money(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          type="range"
          class="budget-slider"
          min="0"
          :max="maxBudget"
          :step="budgetStep"
          :style="{ '--fill': sliderFill }"
        />
        <div class="budget-scale">
          <span>{{ money(0) }}</span>
          <span>{{ money(maxBudget) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.allocated') }}</div>
          <div class="stat-value">{{ money(allocatedTotal) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ money(budget - allocatedTotal) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsSelected') }}</div>
          <div class="stat-value">{{ recommended.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendedItems') }}</h3>
          <button
            class="place-order-btn"
            :disabled="recommended.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="submittedOrder" class="notice success-notice">
          {{ t('restocking.success', { orderNumber: submittedOrder.order_number, days: submittedOrder.lead_time_days }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>
        <div v-if="submitError" class="notice error-notice">{{ submitError }}</div>

        <p class="note">{{ t('restocking.recommendationNote') }}</p>

        <div v-if="recommended.length === 0" class="empty-state">{{ t('restocking.emptyState') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="line in recommended" :key="line.item_sku">
                <td><strong>{{ line.item_sku }}</strong></td>
                <td>{{ translateProductName(line.item_name) }}</td>
                <td><span :class="['badge', line.trend]">{{ t(`trends.${line.trend}`) }}</span></td>
                <td class="num">
                  {{ line.quantity.toLocaleString() }}
                  <span v-if="line.partial" class="partial">/ {{ line.gap.toLocaleString() }} {{ t('restocking.partial') }}</span>
                </td>
                <td class="num">{{ moneyExact(line.unit_cost) }}</td>
                <td class="num"><strong>{{ moneyExact(line.lineTotal) }}</strong></td>
                <td class="num">{{ t('orders.leadTimeDays', { days: line.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(0)
    const submitting = ref(false)
    const submitError = ref(null)
    const submittedOrder = ref(null)

    // Only items whose demand is forecast to grow are candidates. The restock
    // quantity is the growth itself (forecasted - current), and items are ranked
    // by growth % so the fastest-rising demand is funded first.
    const candidates = computed(() => {
      return forecasts.value
        .map(f => ({
          ...f,
          gap: Math.max(0, f.forecasted_demand - f.current_demand),
          growth: f.current_demand > 0
            ? (f.forecasted_demand - f.current_demand) / f.current_demand
            : 0
        }))
        .filter(f => f.gap > 0 && f.unit_cost > 0)
        .sort((a, b) => b.growth - a.growth)
    })

    // Slider max covers every candidate's full gap, so sliding to the end
    // recommends everything. The step is ~1% of that, and the max is rounded
    // up to a whole step so the slider can actually reach it.
    const budgetStep = computed(() => {
      const fullCost = candidates.value.reduce((sum, c) => sum + c.gap * c.unit_cost, 0)
      return Math.max(1, Math.round(fullCost / 100))
    })
    const maxBudget = computed(() => {
      const fullCost = candidates.value.reduce((sum, c) => sum + c.gap * c.unit_cost, 0)
      return Math.ceil(fullCost / budgetStep.value) * budgetStep.value
    })

    // Greedy allocation: fund each candidate's full gap in ranked order. The
    // first item that doesn't fit gets as many units as the remaining budget
    // buys, and allocation stops there. Math is done in integer cents so the
    // client total never drifts above what the server will calculate.
    const recommended = computed(() => {
      let remainingCents = Math.round(budget.value * 100)
      const lines = []
      for (const c of candidates.value) {
        const costCents = Math.round(c.unit_cost * 100)
        const fullCents = costCents * c.gap
        if (fullCents <= remainingCents) {
          lines.push(makeLine(c, c.gap, costCents))
          remainingCents -= fullCents
          continue
        }
        const affordable = Math.floor(remainingCents / costCents)
        if (affordable >= 1) {
          lines.push(makeLine(c, affordable, costCents))
        }
        break
      }
      return lines
    })

    const makeLine = (c, quantity, costCents) => ({
      item_sku: c.item_sku,
      item_name: c.item_name,
      trend: c.trend,
      unit_cost: c.unit_cost,
      lead_time_days: c.lead_time_days,
      gap: c.gap,
      quantity,
      partial: quantity < c.gap,
      lineTotal: (costCents * quantity) / 100
    })

    const allocatedTotal = computed(() => {
      return recommended.value.reduce((sum, line) => sum + line.lineTotal, 0)
    })

    const sliderFill = computed(() => {
      return maxBudget.value > 0 ? `${(budget.value / maxBudget.value) * 100}%` : '0%'
    })

    const money = (amount) => formatCurrency(amount, currentCurrency.value)
    const moneyExact = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
        // Start halfway so the first view shows a mix of full and partial items
        budget.value = Math.round(maxBudget.value / 2 / budgetStep.value) * budgetStep.value
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      submitting.value = true
      submitError.value = null
      submittedOrder.value = null
      try {
        submittedOrder.value = await api.createRestockOrder({
          budget: budget.value,
          items: recommended.value.map(line => ({ item_sku: line.item_sku, quantity: line.quantity }))
        })
      } catch (err) {
        const detail = err.response?.data?.detail
        submitError.value = `${t('restocking.submitError')}: ${typeof detail === 'string' ? detail : err.message}`
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      translateProductName,
      loading,
      error,
      budget,
      budgetStep,
      maxBudget,
      sliderFill,
      recommended,
      allocatedTotal,
      submitting,
      submitError,
      submittedOrder,
      placeOrder,
      money,
      moneyExact
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1rem;
}

.budget-label {
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.budget-value {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.budget-slider {
  width: 100%;
  height: 6px;
  appearance: none;
  -webkit-appearance: none;
  border-radius: 999px;
  background: linear-gradient(to right, #2563eb var(--fill), #e2e8f0 var(--fill));
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fff;
  border: 2px solid #2563eb;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.2);
}

.budget-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #fff;
  border: 2px solid #2563eb;
}

.budget-slider:focus-visible {
  outline: 2px solid #93c5fd;
  outline-offset: 4px;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: #64748b;
}

.place-order-btn {
  background: #0f172a;
  color: #fff;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.125rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.note {
  color: #64748b;
  font-size: 0.8125rem;
  margin: 0 0 1rem;
}

.notice {
  padding: 0.75rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
  margin-bottom: 1rem;
}

.success-notice {
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #065f46;
}

.success-notice a {
  color: #047857;
  font-weight: 600;
  margin-left: 0.5rem;
}

.error-notice {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.num {
  text-align: right;
}

.partial {
  color: #ea580c;
  font-size: 0.75rem;
  margin-left: 0.25rem;
}
</style>
