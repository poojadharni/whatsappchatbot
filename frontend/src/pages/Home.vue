<template>
  <main class="dashboard" :class="{ 'theme-dark': isDarkMode }">
    <header class="topbar">
      <div class="brand-block">
        <div>
          <h1>Prescription Dashboard</h1>
          <p>Manage and review incoming prescriptions</p>
        </div>
      </div>
      <div class="topbar-actions">
        <label class="date-filter"><span>From</span><input v-model="dateFrom" type="date"
            aria-label="Start date" /><span>To</span><input v-model="dateTo" type="date"
            aria-label="End date" /></label>
        <label class="global-search">⌕ <input v-model="searchQuery" placeholder="Search prescriptions..." /></label>
        <button class="theme-toggle" type="button"
          :aria-label="isDarkMode ? 'Switch to light theme' : 'Switch to dark theme'"
          :title="isDarkMode ? 'Switch to light theme' : 'Switch to dark theme'" @click="toggleTheme">
          <svg v-if="isDarkMode" viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="12" cy="12" r="4" />
            <path
              d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
          </svg>
          <svg v-else viewBox="0 0 24 24" aria-hidden="true">
            <path d="M20.5 15.2A8.5 8.5 0 0 1 8.8 3.5 8.5 8.5 0 1 0 20.5 15.2Z" />
          </svg>
        </button>
        <div v-if="deskUser" class="user-menu"><span>{{ userInitials }}</span>{{ deskUser }}</div>
      </div>
    </header>


    <section class="kpi-grid">
      <article class="kpi-card purple" role="button" tabindex="0" @click="filterByCard('All')"
        @keydown.enter="filterByCard('All')" @keydown.space.prevent="filterByCard('All')">
        <div class="kpi-icon">℞</div>
        <div><small>Total Prescriptions</small><strong>{{ dateFilteredPrescriptions.length }}</strong><span
            class="card-hint">View all</span></div>
      </article>
      <article class="kpi-card green" role="button" tabindex="0" @click="filterByCard('Scanned')"
        @keydown.enter="filterByCard('Scanned')" @keydown.space.prevent="filterByCard('Scanned')">
        <div class="kpi-icon">◉</div>
        <div><small>AI Scanned</small><strong>{{ scannedCount }}</strong><span class="card-hint">View scanned</span>
        </div>
      </article>
      <article class="kpi-card orange" role="button" tabindex="0" @click="filterByCard('Pending')"
        @keydown.enter="filterByCard('Pending')" @keydown.space.prevent="filterByCard('Pending')">
        <div class="kpi-icon">◷</div>
        <div><small>Pending Verification</small><strong>{{ pendingCount }}</strong><span class="card-hint">View
            pending</span></div>
      </article>
      <article class="kpi-card blue" role="button" tabindex="0" @click="filterByCard('Order ready')"
        @keydown.enter="filterByCard('Order ready')" @keydown.space.prevent="filterByCard('Order ready')">
        <div class="kpi-icon">↗</div>
        <div><small>Order Ready</small><strong>{{ orderReadyCount }}</strong><span class="card-hint">View order
            ready</span></div>
      </article>
      <article class="kpi-card teal" role="button" tabindex="0" @click="filterByCard('Completed')"
        @keydown.enter="filterByCard('Completed')" @keydown.space.prevent="filterByCard('Completed')">
        <div class="kpi-icon">✓</div>
        <div><small>Completed</small><strong>{{ completedCount }}</strong><span class="card-hint">View completed</span>
        </div>
      </article>
    </section>

    <section class="workspace-grid">
      <article class="queue-panel panel">
        <div class="panel-heading">
          <h2><svg class="heading-icon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M8 6h12M8 12h12M8 18h12M3.5 6h.01M3.5 12h.01M3.5 18h.01" />
            </svg>Prescription Queue</h2>
          <label class="queue-search">⌕ <input v-model="searchQuery"
              placeholder="Search by patient, mobile or ID..." /></label>
        </div>
        <div class="filter-tabs">
          <button v-for="tab in tabs" :key="tab.value" :class="{ selected: activeFilter === tab.value }"
            @click="activeFilter = tab.value">
            {{ tab.label }} <b>{{ tab.count }}</b>
          </button>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Prescription ID</th>
                <th>Patient</th>
                <th>Mobile</th>
                <th>Received</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in paginatedPrescriptions" :key="item.name"
                :class="{ selected: selectedPrescription && selectedPrescription.name === item.name }"
                @click="selectPrescription(item)">
                <td class="rx-id">{{ item.name }}</td>
                <td>{{ item.patient_name || '—' }}</td>
                <td>{{ item.phone_number || '—' }}</td>
                <td>{{ formatDate(item.creation) }}</td>
                <td><span v-if="item.status" class="status-pill">{{ item.status }}</span><span v-else>—</span></td>
                <td><button class="more-button" aria-label="View prescription"
                    @click.stop="selectPrescription(item)">•••</button></td>
              </tr>
              <tr v-if="loading">
                <td colspan="6" class="empty-state">Loading prescriptions...</td>
              </tr>
              <tr v-else-if="!filteredPrescriptions.length">
                <td colspan="6" class="empty-state">No prescriptions found for these filters.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="queue-footer">
          <span>Showing {{ pageStart }} to {{ pageEnd }} of {{ filteredPrescriptions.length }} entries</span>
          <div class="pagination">
            <button :disabled="currentPage <= 1" aria-label="Previous page" @click="currentPage--">‹</button>
            <button v-for="page in pageNumbers" :key="page" :class="{ current: currentPage === page }"
              @click="currentPage = page">{{ page }}</button>
            <button :disabled="currentPage >= pageCount" aria-label="Next page" @click="currentPage++">›</button>
          </div>
        </div>
      </article>

      <article v-if="selectedPrescription" class="details-panel panel">
        <div class="details-heading">
          <h2>℞ &nbsp; Prescription Details</h2><button aria-label="Close details"
            @click="selectedPrescription = null">×</button>
        </div>
        <div class="details-body">
          <div class="prescription-preview">
            <img v-if="selectedPrescription.prescription_image" :src="selectedPrescription.prescription_image"
              alt="Prescription" />
            <p v-else>No prescription image attached.</p>
            <a v-if="selectedPrescription.prescription_image" :href="selectedPrescription.prescription_image"
              target="_blank" rel="noreferrer">⌕ &nbsp; View Full Image</a>
          </div>
          <div class="patient-fields">
            <label>Patient Name<input v-model="selectedPrescription.patient_name" /></label>
            <label>Mobile Number<input v-model="selectedPrescription.phone_number" /></label>
            <label>Doctor Name<input v-model="selectedPrescription.physician_name" /></label>
            <label>Prescription Date<input v-model="selectedPrescription.prescription_date" type="date" /></label>
            <label>Scan Status<input :value="selectedPrescription.scan_status || ''" disabled /></label>
          </div>
        </div>
        <div class="medicine-section">
          <div class="medicine-heading">
            <h3>✎ &nbsp; Medicines Information</h3><button class="add-medicine" type="button" @click="addMedicine">+ Add
              medicine</button>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Medicine Name</th>
                  <th>Dosage</th>
                  <th>Frequency</th>
                  <th>Duration</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(medicine, index) in selectedPrescription.medicines || []" :key="medicine.name || index">
                  <td><input v-model="medicine.medicine_name" aria-label="Medicine name" placeholder="Medicine name" />
                  </td>
                  <td><input v-model="medicine.dosage" aria-label="Dosage" placeholder="Dosage" /></td>
                  <td><input v-model="medicine.frequency" aria-label="Frequency" placeholder="Frequency" /></td>
                  <td><input v-model="medicine.duration" aria-label="Duration" placeholder="Duration" /></td>
                  <td><button class="remove-medicine" type="button" aria-label="Remove medicine"
                      @click="removeMedicine(index)">×</button></td>
                </tr>
                <tr v-if="!(selectedPrescription.medicines || []).length">
                  <td colspan="5" class="empty-state">No medicines recorded. Add a medicine to get started.</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <div class="detail-actions">
          <label>Change Status<select v-model="selectedPrescription.status">
              <option v-for="status in prescriptionStatusOptions" :key="status" :value="status">{{ status }}</option>
            </select></label>
          <label>Allergies<textarea v-model="selectedPrescription.allergies" /></label>
        </div>
        <div class="button-row"><button class="primary-button" :disabled="saving" @click="savePrescription">{{ saving ?
          'Saving...' : 'Save Changes' }}</button><button class="secondary-button"
            @click="selectedPrescription = null">Cancel</button></div>
      </article>
      <article v-else class="details-panel panel empty-detail">
        <div><span>℞</span>
          <h2>Select a prescription</h2>
          <p>Choose a prescription from the queue to view its details.</p>
        </div>
      </article>

      <div v-if="error" class="notice error">{{ error }}</div>
      <div v-if="notice" class="notice">{{ notice }}</div>
    </section>
  </main>
</template>

<script>
const PAGE_SIZE = 10
const PRESCRIPTION_STATUS_OPTIONS = ['Pending', 'Order ready', 'Completed', 'Cancelled']

export default {
  name: 'Home',
  data() {
    return {
      searchQuery: '',
      isDarkMode: false,
      themeObserver: null,
      dateFrom: '',
      dateTo: '',
      activeFilter: 'All',
      currentPage: 1,
      selectedPrescription: null,
      prescriptions: [],
      loading: false,
      saving: false,
      error: '',
      notice: '',
      deskUser: '',
    }
  },
  computed: {
    prescriptionStatusOptions() {
      return PRESCRIPTION_STATUS_OPTIONS
    },
    userInitials() {
      return this.deskUser.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toUpperCase()
    },
    statusOptions() {
      return [...new Set(this.prescriptions.map((item) => item.status).filter(Boolean))].sort()
    },
    tabs() {
      const records = this.dateFilteredPrescriptions
      const statuses = this.statusOptions.map((status) => ({
        label: status,
        value: status,
        count: records.filter((item) => item.status === status).length,
      }))
      return [{ label: 'All', value: 'All', count: records.length }, ...statuses]
    },
    dateFilteredPrescriptions() {
      return this.prescriptions.filter((item) => {
        const date = item.creation ? item.creation.slice(0, 10) : ''
        return (!this.dateFrom || (date && date >= this.dateFrom)) && (!this.dateTo || (date && date <= this.dateTo))
      })
    },
    filteredPrescriptions() {
      const search = this.searchQuery.toLowerCase().trim()
      return this.dateFilteredPrescriptions.filter((item) => {
        const matchesFilter = this.activeFilter === 'All' || item.status === this.activeFilter
        const matchesSearch = !search || [item.name, item.patient_name, item.phone_number, item.physician_name].join(' ').toLowerCase().includes(search)
        return matchesFilter && matchesSearch
      })
    },
    paginatedPrescriptions() {
      const start = (this.currentPage - 1) * PAGE_SIZE
      return this.filteredPrescriptions.slice(start, start + PAGE_SIZE)
    },
    pageCount() {
      return Math.max(1, Math.ceil(this.filteredPrescriptions.length / PAGE_SIZE))
    },
    pageNumbers() {
      const first = Math.max(1, Math.min(this.currentPage - 2, this.pageCount - 4))
      return Array.from({ length: Math.min(5, this.pageCount) }, (_, index) => first + index)
    },
    pageStart() {
      return this.filteredPrescriptions.length ? (this.currentPage - 1) * PAGE_SIZE + 1 : 0
    },
    pageEnd() {
      return Math.min(this.currentPage * PAGE_SIZE, this.filteredPrescriptions.length)
    },
    scannedCount() {
      return this.dateFilteredPrescriptions.filter((item) => item.scan_status === 'Completed').length
    },
    pendingCount() {
      return this.dateFilteredPrescriptions.filter((item) => item.status === 'Pending').length
    },
    completedCount() {
      return this.dateFilteredPrescriptions.filter((item) => item.status === 'Completed').length
    },
    orderReadyCount() {
      return this.dateFilteredPrescriptions.filter((item) => item.status === 'Order ready').length
    },
  },
  watch: {
    searchQuery() { this.currentPage = 1 },
    dateFrom() { this.currentPage = 1 },
    dateTo() { this.currentPage = 1 },
    activeFilter() { this.currentPage = 1 },
    pageCount(value) { if (this.currentPage > value) this.currentPage = value },
  },
  mounted() {
    try {
      const parentWindow = window.parent
      const parentDocument = parentWindow.document
      const syncTheme = () => {
        const root = parentDocument.documentElement
        const theme = root.getAttribute('data-theme') || root.getAttribute('data-theme-mode')
        this.isDarkMode = theme === 'dark'
      }
      syncTheme()
      this.themeObserver = new parentWindow.MutationObserver(syncTheme)
      this.themeObserver.observe(parentDocument.documentElement, {
        attributes: true,
        attributeFilter: ['data-theme', 'data-theme-mode'],
      })
    } catch (error) {
      try {
        this.isDarkMode = window.localStorage.getItem('prescription-dashboard-theme') === 'dark'
      } catch (storageError) {
        this.isDarkMode = false
      }
    }
    try {
      const session = window.parent?.frappe?.session
      this.deskUser = session?.user_fullname || session?.user || ''
    } catch (error) {
      this.deskUser = ''
    }
    this.loadPrescriptions()
  },
  beforeUnmount() {
    this.themeObserver?.disconnect()
  },
  methods: {
    toggleTheme() {
      const theme = this.isDarkMode ? 'light' : 'dark'
      try {
        const parentWindow = window.parent
        const root = parentWindow.document.documentElement
        const desk = parentWindow.frappe

        // Frappe applies its Desk theme to the parent document. Set the mode
        // first, then use its API so the whole Desk (not just this iframe) updates.
        root.setAttribute('data-theme-mode', theme)
        if (desk?.ui?.set_theme) {
          desk.ui.set_theme(theme)
        } else {
          root.setAttribute('data-theme', theme)
        }
        this.isDarkMode = theme === 'dark'

        if (desk?.xcall) {
          desk.xcall('frappe.core.doctype.user.user.switch_theme', {
            theme: theme === 'dark' ? 'Dark' : 'Light',
          }).catch(() => { })
        }
      } catch (error) {
        // If the parent Desk cannot be accessed, keep the dashboard usable.
        this.isDarkMode = theme === 'dark'
      }
    },
    filterByCard(filter) {
      const routeOptions = {
        All: {},
        Scanned: { scan_status: 'Completed' },
        Pending: { status: 'Pending' },
        'Order ready': { status: 'Order ready' },
        Completed: { status: 'Completed' },
      }[filter] || {}
      const desk = window.parent?.frappe || window.frappe
      if (desk?.set_route) {
        desk.route_options = routeOptions
        desk.set_route('List', 'Prescription')
        return
      }
      const query = new URLSearchParams(routeOptions).toString()
      window.location.assign(`/desk/prescription${query ? `?${query}` : ''}`)
    },
    addMedicine() {
      if (!this.selectedPrescription) return
      if (!this.selectedPrescription.medicines) this.selectedPrescription.medicines = []
      this.selectedPrescription.medicines.push({ medicine_name: '', dosage: '', frequency: '', duration: '' })
    },
    removeMedicine(index) {
      this.selectedPrescription.medicines.splice(index, 1)
    },
    async apiRequest(url, options = {}) {
      const response = await fetch(url, {
        ...options,
        headers: {
          ...(options.body ? { 'Content-Type': 'application/json' } : {}),
          'X-Frappe-CSRF-Token': window.csrf_token || '',
          ...options.headers,
        },
      })
      const result = await response.json()
      if (!response.ok) throw new Error(result.exception || result._server_messages || response.statusText)
      return result.data
    },
    async loadPrescriptions() {
      this.loading = true
      this.error = ''
      try {
        const fields = ['name', 'patient_name', 'phone_number', 'status', 'scan_status', 'prescription_date', 'physician_name', 'creation', 'modified']
        const records = []
        const pageSize = 500
        let offset = 0
        let batch
        do {
          const query = new URLSearchParams({ fields: JSON.stringify(fields), limit_page_length: String(pageSize), limit_start: String(offset), order_by: 'modified desc' })
          batch = await this.apiRequest(`/api/resource/Prescription?${query}`)
          records.push(...batch)
          offset += batch.length
        } while (batch.length === pageSize)
        this.prescriptions = records
      } catch (error) {
        this.error = `Could not load prescriptions: ${error.message}`
        this.prescriptions = []
      } finally {
        this.loading = false
      }
    },
    async selectPrescription(item) {
      this.error = ''
      this.notice = ''
      try {
        this.selectedPrescription = await this.apiRequest(`/api/resource/Prescription/${encodeURIComponent(item.name)}`)
      } catch (error) {
        this.error = `Could not load prescription details: ${error.message}`
      }
    },
    async savePrescription() {
      if (!this.selectedPrescription) return
      this.saving = true
      this.error = ''
      this.notice = ''
      const fields = ['patient_name', 'phone_number', 'physician_name', 'prescription_date', 'status', 'allergies', 'medicines']
      const values = Object.fromEntries(fields.map((field) => [field, this.selectedPrescription[field]]))
      // Older dashboard bundles and records may still carry the former status.
      if (values.status === 'Ordered') values.status = 'Order ready'
      try {
        const saved = await this.apiRequest(`/api/resource/Prescription/${encodeURIComponent(this.selectedPrescription.name)}`, {
          method: 'PUT',
          body: JSON.stringify(values),
        })
        this.selectedPrescription = saved
        const index = this.prescriptions.findIndex((item) => item.name === saved.name)
        if (index >= 0) this.prescriptions.splice(index, 1, { ...this.prescriptions[index], ...saved })
        this.notice = 'Prescription saved.'
      } catch (error) {
        this.error = `Could not save prescription: ${error.message}`
      } finally {
        this.saving = false
      }
    },
    formatDate(value) {
      if (!value) return '—'
      return new Intl.DateTimeFormat(undefined, { dateStyle: 'short', timeStyle: 'short' }).format(new Date(value))
    },
  },
}
</script>

<style scoped>
:global(html),
:global(body),
:global(#app) {
  min-height: 100%;
  overflow-x: hidden;
  overflow-y: auto;
}

:global(body) {
  margin: 0;
  background: #f9f7fc;
  color: #26163d;
  font-family: Inter, sans-serif;
}

* {
  box-sizing: border-box;
}

.dashboard {
  min-height: 100vh;
  padding: 12px;
  background: #fbf9fd;
}

.topbar {
  display: flex;
  align-items: center;
  min-height: 48px;
  padding: 0 10px 12px;
  border-bottom: 1px solid #e9e1f2;
}

.topbar h1 {
  margin: 0;
  color: #35134e;
  font-size: 21px;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}

.date-filter,
.global-search {
  display: flex;
  align-items: center;
  gap: 7px;
  border: 1px solid #dfd6e9;
  border-radius: 8px;
  padding: 7px 9px;
  background: #fff;
  color: #4c3d5d;
  font-size: 11px;
}

.date-filter input {
  max-width: 124px;
  border: 0;
  color: #4c3d5d;
  font: inherit;
}

.global-search {
  width: 190px;
}

.global-search input,
.queue-search input {
  width: 100%;
  border: 0;
  outline: 0;
  color: #4b3d58;
  font: inherit;
}

.refresh-button,
.secondary-button {
  border: 1px solid #c42ba1;
  border-radius: 7px;
  padding: 8px 11px;
  background: #fff;
  color: #9a238f;
  cursor: pointer;
  font-size: 11px;
}

.user-menu {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #361545;
  font-size: 11px;
  font-weight: 600;
}

.user-menu span {
  display: grid;
  width: 29px;
  height: 29px;
  place-items: center;
  border-radius: 50%;
  background: #8120a0;
  color: #fff;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 8px;
  margin-top: 10px;
}

.kpi-card {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 82px;
  border: 1px solid transparent;
  border-radius: 9px;
  padding: 12px;
}

.kpi-card.purple {
  background: #f1e9fc;
  border-color: #e9dafa;
}

.kpi-card.green {
  background: #e8faf4;
  border-color: #d0f0e6;
}

.kpi-card.orange {
  background: #fff2e9;
  border-color: #fce1ce;
}

.kpi-card.teal {
  background: #e7faf5;
  border-color: #d1eee7;
}

.kpi-card.blue {
  background: #eaf3ff;
  border-color: #d5e6ff;
}

.kpi-icon {
  display: grid;
  width: 38px;
  height: 38px;
  flex: 0 0 38px;
  place-items: center;
  border-radius: 10px;
  background: #8714a3;
  color: #fff;
  font-size: 23px;
  font-weight: 700;
}

.green .kpi-icon {
  background: #25b879;
}

.orange .kpi-icon {
  background: #f89a30;
}

.teal .kpi-icon {
  background: #19b79c;
}

.blue .kpi-icon {
  background: #4388d1;
}

.kpi-card small,
.kpi-card strong {
  display: block;
}

.kpi-card small {
  font-size: 11px;
  font-weight: 600;
}

.kpi-card strong {
  margin-top: 3px;
  font-size: 23px;
}

.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.08fr) minmax(390px, 1fr);
  gap: 10px;
  margin-top: 10px;
}

.panel {
  min-width: 0;
  overflow: hidden;
  border: 1px solid #e7dcef;
  border-radius: 10px;
  background: #fff;
  box-shadow: 0 2px 6px rgba(74, 20, 104, .03);
}

.queue-panel {
  padding: 12px;
}

.details-panel {
  max-height: calc(100vh - 180px);
  overflow-x: hidden;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
}

.panel-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.panel h2 {
  margin: 0;
  color: #401453;
  font-size: 16px;
}

.queue-search {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 220px;
  border: 1px solid #e1d8e9;
  border-radius: 7px;
  padding: 8px;
  color: #7f6a8c;
  font-size: 11px;
}

.filter-tabs {
  display: flex;
  gap: 6px;
  overflow-x: auto;
  padding: 11px 0 9px;
}

.filter-tabs button {
  flex: 0 0 auto;
  border: 1px solid transparent;
  border-radius: 18px;
  padding: 7px 11px;
  background: #faf5fd;
  color: #493252;
  cursor: pointer;
  font-size: 10px;
  font-weight: 600;
}

.filter-tabs button b {
  margin-left: 3px;
}

.filter-tabs button.selected {
  background: linear-gradient(90deg, #8d1ca5, #c432aa);
  color: white;
}

.table-wrap {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
}

th {
  padding: 8px 6px;
  border-bottom: 1px solid #eee8f1;
  color: #4c3b59;
  text-align: left;
  font-size: 10px;
}

td {
  padding: 8px 6px;
  border-bottom: 1px solid #f0ebf3;
  color: #4a3f51;
  white-space: nowrap;
}

tbody tr {
  cursor: pointer;
}

tbody tr:hover,
tbody tr.selected {
  background: #f7ecfd;
}

.rx-id {
  color: #5f1981;
  font-weight: 700;
}

.status-pill {
  display: inline-block;
  border-radius: 13px;
  padding: 4px 8px;
  background: #eee5ff;
  color: #7627b0;
  font-size: 10px;
  font-weight: 700;
}

.more-button {
  border: 0;
  border-radius: 7px;
  padding: 3px 7px;
  background: #f4e8fa;
  color: #8c1ba2;
  cursor: pointer;
}

.empty-state {
  padding: 28px;
  color: #8d7e96;
  text-align: center;
}

.queue-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-top: 11px;
  color: #70627b;
  font-size: 10px;
}

.pagination {
  display: flex;
  gap: 3px;
}

.pagination button {
  min-width: 25px;
  height: 25px;
  border: 1px solid #e8e0ee;
  border-radius: 6px;
  background: #fff;
  color: #634c70;
  cursor: pointer;
}

.pagination button:disabled {
  opacity: .4;
  cursor: default;
}

.pagination .current {
  border-color: #8a1da1;
  background: #8a1da1;
  color: white;
}

.details-heading {
  position: sticky;
  z-index: 2;
  top: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  background: linear-gradient(90deg, #741580, #c52a9c);
  color: #fff;
}

.details-heading h2 {
  color: #fff;
}

.details-heading button {
  border: 0;
  background: transparent;
  color: #fff;
  cursor: pointer;
  font-size: 25px;
}

.details-body {
  display: grid;
  grid-template-columns: .85fr 1.15fr;
  gap: 12px;
  padding: 12px 14px;
}

.prescription-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 150px;
  border-radius: 7px;
  background: #f7f3f9;
  color: #76617e;
  text-align: center;
}

.prescription-preview img {
  display: block;
  max-width: 100%;
  max-height: 210px;
  object-fit: contain;
}

.prescription-preview p {
  margin: 12px;
}

.prescription-preview a {
  border: 1px solid #ddd0e7;
  border-radius: 6px;
  padding: 7px 10px;
  background: white;
  color: #6b267f;
  font-size: 10px;
  text-decoration: none;
}

.patient-fields {
  display: grid;
  gap: 7px;
}

.patient-fields label,
.detail-actions label {
  display: grid;
  gap: 3px;
  color: #452052;
  font-size: 10px;
  font-weight: 600;
}

.patient-fields input,
.detail-actions select,
.detail-actions textarea {
  width: 100%;
  border: 1px solid #dfd7e6;
  border-radius: 6px;
  padding: 7px;
  outline: 0;
  background: #fff;
  color: #3f2d4b;
  font: inherit;
  font-size: 11px;
}

.medicine-section {
  padding: 0 14px 10px;
}

.medicine-section h3 {
  margin: 0 0 7px;
  border-radius: 7px;
  padding: 7px 9px;
  background: #f2e8fb;
  color: #642179;
  font-size: 11px;
}

.medicine-section th,
.medicine-section td {
  padding: 7px 5px;
  font-size: 10px;
}

.detail-actions {
  display: grid;
  grid-template-columns: .9fr 1.1fr;
  gap: 8px;
  padding: 5px 14px 10px;
}

.detail-actions textarea {
  min-height: 46px;
  resize: vertical;
}

.button-row {
  display: flex;
  justify-content: flex-end;
  gap: 7px;
  padding: 0 14px 12px;
}

.primary-button {
  border: 0;
  border-radius: 7px;
  padding: 8px 13px;
  background: linear-gradient(90deg, #54206f, #b83c91);
  color: #fff;
  cursor: pointer;
  font-size: 11px;
}

.primary-button:disabled,
.refresh-button:disabled {
  opacity: .6;
  cursor: wait;
}

.empty-detail {
  display: grid;
  min-height: 350px;
  place-items: center;
  text-align: center;
}

.empty-detail div {
  color: #76617e;
}

.empty-detail span {
  display: inline-grid;
  width: 55px;
  height: 55px;
  place-items: center;
  border-radius: 17px;
  background: #f1e4fa;
  color: #8d22a3;
  font-size: 30px;
}

.empty-detail p {
  font-size: 12px;
}

.notice {
  margin: 10px 0 0;
  border-radius: 7px;
  padding: 9px 11px;
  background: #e8faf4;
  color: #176a4c;
  font-size: 12px;
}

.notice.error {
  background: #ffe8ec;
  color: #a21e3a;
}

@media (max-width: 900px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }

  .details-panel {
    max-height: none;
  }

  .kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 650px) {
  .dashboard {
    padding: 8px;
  }

  .workspace-grid {
    grid-template-columns: 1fr;
  }

  .topbar {
    align-items: flex-start;
    flex-direction: column;
    gap: 9px;
  }

  .topbar-actions {
    width: 100%;
    flex-wrap: wrap;
    margin-left: 0;
  }

  .global-search {
    flex: 1;
  }

  .date-filter {
    flex-wrap: wrap;
  }

  .date-filter input {
    max-width: 110px;
  }

  .kpi-grid {
    grid-template-columns: 1fr 1fr;
  }

  .panel-heading {
    align-items: flex-start;
    flex-direction: column;
  }

  .queue-search {
    width: 100%;
  }

  .details-panel {
    max-height: none;
  }

  .details-body,
  .detail-actions {
    grid-template-columns: 1fr;
  }

  .queue-footer {
    align-items: flex-start;
    flex-direction: column;
  }
}

.topbar {
  min-height: 72px;
  gap: 24px;
  padding: 12px 18px;
  border: 1px solid #eee7f3;
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 3px 14px rgba(48, 24, 68, .04);
}

.brand-block {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 0 0 auto;
}

.brand-mark {
  display: grid;
  width: 42px;
  height: 42px;
  place-items: center;
  border-radius: 12px;
  background: #f3eafa;
  color: #72228f;
}

.brand-mark svg {
  width: 22px;
  height: 22px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
}

.topbar h1 {
  margin: 0;
  color: #35134e;
  font-size: 18px;
  letter-spacing: -.25px;
}

.brand-block p {
  margin: 4px 0 0;
  color: #887a91;
  font-size: 11px;
}

.topbar-actions {
  gap: 9px;
}

.date-filter,
.global-search {
  border-color: #e7e0ec;
  border-radius: 9px;
  padding: 9px 10px;
  color: #665773;
}

.date-filter {
  padding-top: 1px;
  padding-bottom: 1px;
}

.refresh-button {
  border-color: #ded3e7;
  border-radius: 8px;
  padding: 9px 13px;
  color: #66217f;
  font-weight: 600;
}

.refresh-button:hover {
  background: #faf6fc;
  border-color: #cbb6d9;
}

.panel-heading h2 {
  display: flex;
  align-items: center;
  gap: 9px;
}

.heading-icon {
  width: 19px;
  height: 19px;
  fill: none;
  stroke: #782b92;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.queue-search {
  width: 250px;
  border-radius: 8px;
  padding: 9px 10px;
}

@media (max-width: 900px) {
  .topbar {
    flex-wrap: wrap;
  }

  .topbar-actions {
    flex-wrap: wrap;
  }
}

@media (max-width: 650px) {
  .topbar {
    align-items: flex-start;
    gap: 14px;
    padding: 13px;
  }

  .topbar-actions {
    justify-content: flex-start;
  }

  .queue-search {
    width: 100%;
  }
}

.kpi-card {
  cursor: pointer;
  transition: transform .15s ease, box-shadow .15s ease;
}

.kpi-card:hover,
.kpi-card:focus-visible {
  transform: translateY(-2px);
  box-shadow: 0 5px 14px rgba(74, 20, 104, .1);
  outline: none;
}

.kpi-card.active {
  box-shadow: inset 0 0 0 2px rgba(102, 33, 127, .28);
}

.card-hint {
  display: block;
  margin-top: 4px;
  color: #75627f;
  font-size: 10px;
}

.medicine-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 7px;
}

.medicine-section .medicine-heading h3 {
  margin: 0;
  flex: 1;
}

.add-medicine {
  flex: 0 0 auto;
  border: 1px solid #e3d7eb;
  border-radius: 6px;
  padding: 6px 9px;
  background: #fff;
  color: #66217f;
  cursor: pointer;
  font-size: 10px;
  font-weight: 600;
}

.medicine-section td input {
  width: 100%;
  min-width: 90px;
  border: 1px solid #e4dce9;
  border-radius: 5px;
  padding: 6px;
  color: #3f2d4b;
  font: inherit;
  font-size: 10px;
}

.remove-medicine {
  border: 0;
  border-radius: 5px;
  padding: 3px 7px;
  background: #fff0f1;
  color: #a8324e;
  cursor: pointer;
  font-size: 16px;
}

.theme-toggle {
  display: grid;
  width: 36px;
  height: 36px;
  flex: 0 0 36px;
  place-items: center;
  border: 1px solid #e4dce9;
  border-radius: 9px;
  background: #fff;
  color: #63327c;
  cursor: pointer;
}

.theme-toggle:hover {
  background: #f8f3fb;
}

.theme-toggle svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.dashboard.theme-dark {
  background: #11141b;
  color: #e7e5ec;
}

.theme-dark .topbar,
.theme-dark .panel {
  border-color: #2b303c;
  background: #191d26;
  box-shadow: 0 3px 14px rgba(0, 0, 0, .18);
}

.theme-dark .topbar h1,
.theme-dark .panel h2,
.theme-dark .user-menu,
.theme-dark .patient-fields label,
.theme-dark .detail-actions label {
  color: #eee9f4;
}

.theme-dark .brand-block p,
.theme-dark .card-hint,
.theme-dark .queue-footer,
.theme-dark .empty-detail div {
  color: #a9a4b4;
}

.theme-dark .brand-mark {
  background: #30213c;
  color: #d8a9ed;
}

.theme-dark .date-filter,
.theme-dark .global-search,
.theme-dark .queue-search,
.theme-dark .theme-toggle,
.theme-dark .pagination button,
.theme-dark .medicine-section td input,
.theme-dark .patient-fields input,
.theme-dark .detail-actions select,
.theme-dark .detail-actions textarea {
  border-color: #383e4c;
  background: #202530;
  color: #e7e5ec;
}

.theme-dark .date-filter input,
.theme-dark .global-search input,
.theme-dark .queue-search input {
  background: transparent;
  color: #e7e5ec;
  color-scheme: dark;
}

.theme-dark .theme-toggle {
  color: #f2cb76;
}

.theme-dark .theme-toggle:hover {
  background: #292e39;
}

.theme-dark .kpi-card.purple {
  border-color: #4d3763;
  background: #2a2035;
}

.theme-dark .kpi-card.green,
.theme-dark .kpi-card.teal {
  border-color: #28564d;
  background: #1c302d;
}

.theme-dark .kpi-card.orange {
  border-color: #60462f;
  background: #34291f;
}

.theme-dark .kpi-card.blue {
  border-color: #304b68;
  background: #202d3b;
}

.theme-dark .kpi-card small {
  color: #e4deeb;
}

.theme-dark .filter-tabs button {
  background: #252a35;
  color: #d5cfdd;
}

.theme-dark .filter-tabs button.selected {
  background: linear-gradient(90deg, #74258a, #a52c8a);
  color: #fff;
}

.theme-dark th {
  border-color: #303541;
  color: #c8c3d0;
}

.theme-dark td {
  border-color: #2b303b;
  color: #d7d3de;
}

.theme-dark tbody tr:hover,
.theme-dark tbody tr.selected {
  background: #292333;
}

.theme-dark .rx-id {
  color: #d6a4ed;
}

.theme-dark .status-pill {
  background: #382b49;
  color: #d4a8ef;
}

.theme-dark .more-button {
  background: #35283f;
  color: #d6a4ed;
}

.theme-dark .pagination button {
  color: #d7d3de;
}

.theme-dark .pagination .current {
  border-color: #8a1da1;
  background: #8a1da1;
  color: #fff;
}

.theme-dark .prescription-preview {
  background: #202530;
  color: #b1aaba;
}

.theme-dark .prescription-preview a,
.theme-dark .add-medicine {
  border-color: #3b3446;
  background: #242832;
  color: #dfb7ee;
}

.theme-dark .medicine-section h3 {
  background: #30243a;
  color: #dfb7ee;
}

.theme-dark .remove-medicine {
  background: #40232d;
  color: #ff9bad;
}

.theme-dark .empty-detail span {
  background: #30213c;
  color: #d8a9ed;
}

.theme-dark .details-heading {
  background: linear-gradient(90deg, #51205e, #80215f);
}

.theme-dark .notice {
  background: #17382e;
  color: #9de3c5;
}

.theme-dark .notice.error {
  background: #40232d;
  color: #ff9bad;
}
</style>
