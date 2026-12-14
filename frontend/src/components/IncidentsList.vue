<template>
    <content-card title="Incidents">
        <template v-slot:header-right>
            <div class="flex items-center gap-2">
                <span v-if="openCount > 0" class="badge badge-error">{{ openCount }} open</span>
                <search-input v-model="searchTerm" placeholder="Search incidents..." />
                <dropdown-button v-if="openCount > 0" :items="dismissItems" @item-clicked="handleDismissAction">
                    <button class="btn btn-sm flex items-center space-x-2">
                        <font-awesome-icon :icon="['fas', 'broom']" />Dismiss
                    </button>
                </dropdown-button>
            </div>
        </template>
        <p v-if="error" class="text-error text-sm mb-2">{{ error }}</p>
        <div v-if="incidents.length === 0" class="text-center mb-4">
            <p class="text-base-content/60 font-semibold">{{ emptyText(searchTerm ? 'No incidents found matching search.' : 'No incidents — all good!') }}</p>
        </div>
        <div v-else>
            <table class="table w-full mb-3">
                <thead>
                    <tr>
                        <th class="w-px whitespace-nowrap">
                            <label class="flex items-center gap-2 cursor-pointer">
                                <input
                                    type="checkbox"
                                    class="checkbox checkbox-sm"
                                    :checked="allSelected"
                                    :indeterminate="someSelected"
                                    @change="toggleSelectAll"
                                />
                                <span>Select all</span>
                            </label>
                        </th>
                        <th class="text-center">Id</th>
                        <th>Process</th>
                        <th class="text-center">Status</th>
                        <th class="text-center">Created</th>
                    </tr>
                </thead>
                <tbody>
                    <template v-for="incident in incidents" :key="incident.id">
                        <tr
                            class="hover:bg-base-300 cursor-pointer"
                            @click="toggleExpand(incident.id)"
                        >
                            <td class="w-px">
                                <div class="flex items-center gap-3">
                                    <input
                                        v-model="selectedIds"
                                        type="checkbox"
                                        class="checkbox checkbox-sm"
                                        :value="incident.id"
                                        @click.stop
                                    />
                                    <button
                                        type="button"
                                        class="btn btn-ghost btn-xs min-w-10 min-h-10"
                                        :aria-label="`Incident ${incident.id} details`"
                                        :aria-expanded="expandedId === incident.id"
                                        :aria-controls="`incident-details-${incident.id}`"
                                        @click.stop="toggleExpand(incident.id)"
                                    >
                                        <font-awesome-icon
                                            :icon="['fas', 'caret-right']"
                                            :class="['transition-transform duration-200', { 'rotate-90': expandedId === incident.id }]"
                                            aria-hidden="true"
                                        />
                                    </button>
                                </div>
                            </td>
                            <td class="text-center">{{ incident.id }}</td>
                            <td>
                                <process-label :process-id="incident.process_id" />
                            </td>
                            <td class="text-center">
                                <status-badge kind="incident" :status="incident.status" compact />
                            </td>
                            <td class="text-center">{{ $formatDateTime(incident.created_at) }}</td>
                        </tr>
                        <tr v-show="expandedId === incident.id" :id="`incident-details-${incident.id}`">
                            <td colspan="5" class="bg-base-200 p-4">
                                <div v-if="expandedId === incident.id" class="flex gap-6">
                                    <!-- Left: metadata -->
                                    <div class="flex-1 min-w-0">
                                        <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
                                            <dt class="font-semibold text-right">Session</dt>
                                            <dd>
                                                <router-link
                                                    :to="{ name: 'session.edit', params: { id: incident.session_id } }"
                                                    class="link link-primary"
                                                    @click.stop
                                                >
                                                    #{{ incident.session_id }}
                                                </router-link>
                                            </dd>
                                            <dt class="font-semibold text-right">Status</dt>
                                            <dd><status-badge kind="incident" :status="incident.status" /></dd>
                                            <template v-if="incident.resolution_note">
                                                <dt class="font-semibold text-right">Resolution note</dt>
                                                <dd>{{ incident.resolution_note }}</dd>
                                            </template>
                                            <template v-if="incident.rescheduled_session_id">
                                                <dt class="font-semibold text-right">Rescheduled session</dt>
                                                <dd>
                                                    <router-link
                                                        :to="{ name: 'session.edit', params: { id: incident.rescheduled_session_id } }"
                                                        class="link link-primary"
                                                        @click.stop
                                                    >
                                                        #{{ incident.rescheduled_session_id }}
                                                    </router-link>
                                                </dd>
                                            </template>
                                            <template v-if="incident.ai_resolution_suggestion">
                                                <dt class="font-semibold text-right">AI suggestion</dt>
                                                <dd>{{ incident.ai_resolution_suggestion }}</dd>
                                            </template>
                                            <dt class="font-semibold text-right">Updated</dt>
                                            <dd>{{ $formatDateTime(incident.updated_at) }}</dd>
                                        </dl>
                                    </div>
                                    <!-- Right: error trace -->
                                    <div class="flex-1 min-w-0">
                                        <p class="text-sm font-semibold mb-1">Error trace</p>
                                        <div v-if="incident.error_trace && incident.error_trace.length > 0" class="max-h-48 overflow-y-auto bg-base-300 rounded p-2">
                                            <div v-for="(entry, idx) in incident.error_trace" :key="idx" class="mb-2 last:mb-0">
                                                <pre class="text-xs font-mono whitespace-pre-wrap break-all"><span v-if="entry.exception_type" class="font-bold">{{ entry.exception_type }}: </span><span v-if="entry.exception_message">{{ entry.exception_message }}
</span><span v-if="entry.message && entry.message !== entry.exception_message">{{ entry.message }}
</span><span v-if="entry.traceback" class="opacity-75">{{ entry.traceback }}</span></pre>
                                            </div>
                                        </div>
                                        <p v-else class="text-sm text-base-content/50">No error trace.</p>
                                    </div>
                                </div>
                                <div v-if="expandedId === incident.id && incident.status === 'new'" class="flex justify-end gap-2 mt-4">
                                    <button class="btn btn-sm btn-warning" @click.stop="resolveIncident(incident.id, 'dismissed')">Dismiss</button>
                                    <button class="btn btn-sm btn-success" @click.stop="resolveIncident(incident.id, 'rescheduled')">Reschedule</button>
                                </div>
                            </td>
                        </tr>
                    </template>
                </tbody>
            </table>

            <div class="flex items-center justify-end gap-2 pr-4">
                <label class="flex items-center gap-2 text-sm text-base-content/70">
                    Per page
                    <select v-model="pageSize" class="select select-sm select-bordered">
                        <option v-for="option in pageSizeOptions" :key="option" :value="option">{{ option }}</option>
                    </select>
                </label>
                <page-navigation :currentPage="page" :totalPages="totalPages"
                    @change-page="handlePageChange"></page-navigation>
            </div>
        </div>
    </content-card>
</template>

<script>
import ContentCard from './ContentCard.vue'
import DropdownButton from './DropdownButton.vue'
import PageNavigation from '@/components/PageNavigation.vue'
import ProcessLabel from '@/components/ProcessLabel.vue'
import SearchInput from '@/components/SearchInput.vue'
import { incidentsAPI } from '@/services/automationserver'
import { useAlertStore } from '@/stores/alertStore'
import pagedList from '@/mixins/pagedList'
import StatusBadge from '@/components/StatusBadge.vue'

export default {
    name: 'IncidentsList',
    components: {
        ContentCard,
        DropdownButton,
        PageNavigation,
        ProcessLabel,
        SearchInput, StatusBadge
    },
    mixins: [pagedList],
    setup() {
        const alertStore = useAlertStore()
        // 200 is the backend limit for GET /incidents (incident_router.py: size le=200)
        const pageSizeOptions = [5, 10, 20, 50, 100, 200]
        return { alertStore, pageSizeOptions }
    },
    props: {
        size: {
            type: Number,
            default: 5
        }
    },
    data() {
        return {
            tableKey: 'incidents',
            openCount: 0,
            expandedId: null,
            selectedIds: []
        }
    },
    computed: {
        incidents() {
            return this.items
        },
        allSelected() {
            return this.incidents.length > 0 && this.selectedIds.length === this.incidents.length
        },
        someSelected() {
            return this.selectedIds.length > 0 && !this.allSelected
        },
        dismissItems() {
            const selected = this.selectedIds.length
            return [
                {
                    text: selected > 0 ? `Dismiss selected (${selected})` : 'Dismiss selected',
                    action: 'selected',
                    disabled: selected === 0
                },
                { text: 'Dismiss page', action: 'page', disabled: this.incidents.length === 0 },
                { text: `Dismiss all (${this.openCount})`, action: 'all' }
            ]
        },
        pageSize: {
            get() {
                const stored = this.tableStateStore.getOption('incidents', 'pageSize', this.size)
                // Fall back to the default if the session holds a value that is no longer offered
                return this.pageSizeOptions.includes(stored) ? stored : this.size
            },
            set(value) {
                this.tableStateStore.setOption('incidents', 'pageSize', value)
            }
        }
    },
    created() {
        // The list itself is loaded by the pagedList mixin; the open count and the
        // 15 s refresh of both are handled here
        this.poll(() => this.refreshAll(), 15000)
        this.fetchOpenCount()
    },
    watch: {
        pageSize() {
            this.page = 1
            this.refresh()
        }
    },
    methods: {
        fetchPage({ page, size, search }) {
            return incidentsAPI.getIncidents(page, size, search, 'new')
        },
        onPageLoaded(incidents) {
            // Only keep ticks for rows that are still on screen
            const visibleIds = new Set(incidents.map((incident) => incident.id))
            this.selectedIds = this.selectedIds.filter((id) => visibleIds.has(id))
        },
        async fetchOpenCount() {
            try {
                this.openCount = await incidentsAPI.getOpenIncidentCount()
            } catch {
                // The list shows the error; the badge keeps its last value
            }
        },
        refreshAll() {
            return Promise.all([this.refresh(), this.fetchOpenCount()])
        },
        toggleExpand(id) {
            this.expandedId = this.expandedId === id ? null : id
        },
        toggleSelectAll() {
            this.selectedIds = this.allSelected ? [] : this.incidents.map((incident) => incident.id)
        },
        async dismissIncidents(ids, confirmMessage) {
            if (!confirm(confirmMessage)) return
            try {
                const count = await incidentsAPI.dismissIncidents(ids)
                this.alertStore.addAlert({ type: 'success', message: `${count} incidents dismissed.` })
                this.expandedId = null
                this.selectedIds = []
                await this.refreshAll()
            } catch (error) {
                this.alertStore.addAlert({ type: 'error', message: error.message })
            }
        },
        handleDismissAction(action) {
            if (action === 'selected') this.dismissSelected()
            else if (action === 'page') this.dismissPage()
            else if (action === 'all') this.dismissAll()
        },
        async dismissPage() {
            const ids = this.incidents.map((incident) => incident.id)
            await this.dismissIncidents(ids, `Dismiss the ${ids.length} incidents on this page? This cannot be undone.`)
        },
        async dismissSelected() {
            const ids = [...this.selectedIds]
            await this.dismissIncidents(ids, `Dismiss the ${ids.length} selected incidents? This cannot be undone.`)
        },
        async dismissAll() {
            const confirmed = confirm(`Dismiss all ${this.openCount} open incidents? This cannot be undone.`)
            if (!confirmed) return
            try {
                const count = await incidentsAPI.dismissAllIncidents()
                this.alertStore.addAlert({ type: 'success', message: `${count} incidents dismissed.` })
                this.expandedId = null
                await this.refreshAll()
            } catch (error) {
                this.alertStore.addAlert({ type: 'error', message: error.message })
            }
        },
        async resolveIncident(id, status) {
            try {
                await incidentsAPI.resolveIncident(id, status)
                this.alertStore.addAlert({ type: 'success', message: `Incident ${status}.` })
                this.expandedId = null
                await this.refreshAll()
            } catch (error) {
                this.alertStore.addAlert({ type: 'error', message: error.message })
            }
        },
    }
}
</script>
