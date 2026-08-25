<template>
  <div class="inspection-page">
    <div class="page-header">
      <h2>设备点检 Equipment Inspection</h2>
    </div>

    <el-tabs v-model="activeTab" class="inspection-tabs">
      <el-tab-pane label="点检计划" name="plans">
        <div class="card">
          <div class="toolbar">
            <div class="filter-section">
              <el-select v-model="statusFilter" placeholder="计划状态" clearable style="width: 150px" @change="filterPlans">
                <el-option label="全部" value="" />
                <el-option label="待点检" value="pending" />
                <el-option label="已逾期" value="overdue" />
                <el-option label="正常" value="normal" />
              </el-select>
            </div>
            <el-button type="primary" :icon="Plus" @click="showAddPlanDialog">新增点检计划</el-button>
          </div>

          <el-table :data="filteredPlans" v-loading="plansLoading" stripe style="width: 100%" class="data-table">
            <el-table-column label="设备" min-width="180">
              <template #default="{ row }">
                <div class="equipment-cell">
                  <span class="equipment-name">{{ row.equipment?.name || '-' }}</span>
                  <el-tag size="small" type="info" effect="plain">{{ row.equipment?.code }}</el-tag>
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="cycle_days" label="周期(天)" width="100" />
            <el-table-column label="上次点检时间" width="180">
              <template #default="{ row }">
                {{ formatDate(row.last_inspection_at) }}
              </template>
            </el-table-column>
            <el-table-column label="下次到期时间" width="180">
              <template #default="{ row }">
                <span :class="getDueClass(row)">{{ formatDate(row.next_due_at) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="getPlanStatusType(row)" effect="plain">
                  {{ getPlanStatusText(row) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="设备状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getEquipmentStatusType(row.equipment?.status)" size="small">
                  {{ getEquipmentStatusText(row.equipment?.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="280" fixed="right">
              <template #default="{ row }">
                <el-button type="success" link @click="showRecordDialog(row, 'normal')">正常</el-button>
                <el-button type="danger" link @click="showRecordDialog(row, 'abnormal')">异常</el-button>
                <el-button type="primary" link @click="showRecordsDialog(row)">记录</el-button>
                <el-button type="warning" link @click="handleDeletePlan(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <el-tab-pane label="保养工单" name="maintenance">
        <div class="card">
          <el-table :data="maintenanceOrders" v-loading="maintenanceLoading" stripe style="width: 100%" class="data-table">
            <el-table-column prop="order_no" label="工单编号" width="180" />
            <el-table-column label="设备" min-width="150">
              <template #default="{ row }">
                {{ row.equipment?.name || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
            <el-table-column prop="assignee" label="负责人" width="120">
              <template #default="{ row }">{{ row.assignee || '-' }}</template>
            </el-table-column>
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getMaintenanceStatusType(row.status)" effect="plain" size="small">
                  {{ getMaintenanceStatusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="创建时间" width="180">
              <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button v-if="row.status === 'pending'" type="success" link @click="completeMaintenance(row)">完成</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="addPlanDialogVisible" title="新增点检计划" width="500px">
      <el-form ref="planFormRef" :model="planForm" :rules="planRules" label-width="120px">
        <el-form-item label="设备" prop="equipment_id">
          <el-select v-model="planForm.equipment_id" placeholder="选择设备" style="width: 100%">
            <el-option
              v-for="e in availableEquipments"
              :key="e.id"
              :label="`${e.name} (${e.code})`"
              :value="e.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="点检周期(天)" prop="cycle_days">
          <el-input-number v-model="planForm.cycle_days" :min="1" :max="365" style="width: 100%" />
        </el-form-item>
        <el-form-item label="上次点检时间">
          <el-date-picker
            v-model="planForm.last_inspection_at"
            type="datetime"
            placeholder="留空则从现在开始计算"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addPlanDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitPlanLoading" @click="handleAddPlan">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="recordDialogVisible" :title="`点检登记 - ${recordResult === 'abnormal' ? '异常' : '正常'}`" width="500px">
      <el-form label-width="100px">
        <el-form-item label="设备">
          <span>{{ currentPlan?.equipment?.name }} ({{ currentPlan?.equipment?.code }})</span>
        </el-form-item>
        <el-form-item label="点检结果">
          <el-tag :type="recordResult === 'abnormal' ? 'danger' : 'success'">
            {{ recordResult === 'abnormal' ? '异常' : '正常' }}
          </el-tag>
        </el-form-item>
        <el-form-item label="点检人">
          <el-input v-model="recordForm.inspector" placeholder="请输入点检人姓名" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="recordForm.remark" type="textarea" :rows="3" placeholder="请输入点检情况备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recordDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRecord">提交登记</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="recordsDialogVisible" title="点检记录" width="750px">
      <el-table :data="planRecords" stripe size="small" style="width: 100%">
        <el-table-column label="点检时间" width="180">
          <template #default="{ row }">{{ formatDate(row.inspected_at) }}</template>
        </el-table-column>
        <el-table-column label="结果" width="100">
          <template #default="{ row }">
            <el-tag :type="row.result === 'abnormal' ? 'danger' : 'success'" size="small">
              {{ row.result === 'abnormal' ? '异常' : '正常' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="inspector" label="点检人" width="120" />
        <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button
              v-if="row.result === 'abnormal' && !row.has_maintenance"
              type="warning"
              link
              size="small"
              @click="generateMaintenance(row)"
            >
              生成工单
            </el-button>
            <span v-else-if="row.result === 'abnormal'" class="generated-text">已生成</span>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import api from '../api'
import {
  getInspectionPlans,
  createInspectionPlan,
  deleteInspectionPlan,
  submitInspectionRecord,
  getInspectionRecords,
  generateMaintenanceOrder,
  getMaintenanceOrders,
  updateMaintenanceOrder
} from '../api/inspection'

const activeTab = ref('plans')

const plans = ref<any[]>([])
const plansLoading = ref(false)
const statusFilter = ref('')
const filteredPlans = ref<any[]>([])

const equipments = ref<any[]>([])
const availableEquipments = ref<any[]>([])

const maintenanceOrders = ref<any[]>([])
const maintenanceLoading = ref(false)

const addPlanDialogVisible = ref(false)
const submitPlanLoading = ref(false)
const planFormRef = ref()
const planForm = reactive({
  equipment_id: null as number | null,
  cycle_days: 7,
  last_inspection_at: null as Date | null
})
const planRules = {
  equipment_id: [{ required: true, message: '请选择设备', trigger: 'change' }],
  cycle_days: [{ required: true, message: '请输入点检周期', trigger: 'blur' }]
}

const recordDialogVisible = ref(false)
const currentPlan = ref<any>(null)
const recordResult = ref('normal')
const recordForm = reactive({
  remark: '',
  inspector: ''
})

const recordsDialogVisible = ref(false)
const planRecords = ref<any[]>([])

function isOverdue(plan: any) {
  if (!plan.next_due_at) return false
  return new Date(plan.next_due_at) < new Date()
}

function isDueSoon(plan: any) {
  if (!plan.next_due_at) return false
  const now = new Date()
  const due = new Date(plan.next_due_at)
  const diff = (due.getTime() - now.getTime()) / (1000 * 60 * 60 * 24)
  return diff >= 0 && diff <= 1
}

function filterPlans() {
  if (!statusFilter.value) {
    filteredPlans.value = plans.value
    return
  }
  filteredPlans.value = plans.value.filter((p: any) => {
    const overdue = isOverdue(p)
    if (statusFilter.value === 'overdue') return overdue
    if (statusFilter.value === 'pending') return isDueSoon(p)
    if (statusFilter.value === 'normal') return !overdue && !isDueSoon(p)
    return true
  })
}

async function fetchPlans() {
  plansLoading.value = true
  try {
    const response = await getInspectionPlans()
    if (response.data.code === 200) {
      plans.value = response.data.data
      filterPlans()
    }
  } catch (error) {
    ElMessage.error('获取点检计划失败')
  } finally {
    plansLoading.value = false
  }
}

async function fetchEquipments() {
  try {
    const response = await api.get('/equipments')
    if (response.data.code === 200) {
      equipments.value = response.data.data
      const planEquipmentIds = new Set(plans.value.map((p: any) => p.equipment_id))
      availableEquipments.value = response.data.data.filter((e: any) => !planEquipmentIds.has(e.id))
    }
  } catch (error) {
    ElMessage.error('获取设备列表失败')
  }
}

async function fetchMaintenanceOrders() {
  maintenanceLoading.value = true
  try {
    const response = await getMaintenanceOrders()
    if (response.data.code === 200) {
      maintenanceOrders.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取保养工单失败')
  } finally {
    maintenanceLoading.value = false
  }
}

function showAddPlanDialog() {
  Object.assign(planForm, { equipment_id: null, cycle_days: 7, last_inspection_at: null })
  addPlanDialogVisible.value = true
}

async function handleAddPlan() {
  await planFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submitPlanLoading.value = true
    try {
      const payload: any = {
        equipment_id: planForm.equipment_id,
        cycle_days: planForm.cycle_days
      }
      if (planForm.last_inspection_at) {
        payload.last_inspection_at = planForm.last_inspection_at instanceof Date
          ? planForm.last_inspection_at.toISOString()
          : planForm.last_inspection_at
      }
      const response = await createInspectionPlan(payload)
      if (response.data.code === 200) {
        ElMessage.success('点检计划创建成功')
        addPlanDialogVisible.value = false
        fetchPlans()
      } else {
        ElMessage.error(response.data.message || '创建失败')
      }
    } catch (error: any) {
      ElMessage.error(error.response?.data?.message || '创建失败')
    } finally {
      submitPlanLoading.value = false
    }
  })
}

function showRecordDialog(plan: any, result: string) {
  currentPlan.value = plan
  recordResult.value = result
  recordForm.remark = ''
  recordForm.inspector = ''
  recordDialogVisible.value = true
}

async function submitRecord() {
  if (!currentPlan.value) return
  try {
    const response = await submitInspectionRecord(currentPlan.value.id, {
      result: recordResult.value,
      remark: recordForm.remark,
      inspector: recordForm.inspector
    })
    if (response.data.code === 200) {
      ElMessage.success('点检登记成功')
      recordDialogVisible.value = false
      fetchPlans()
      fetchEquipments()
      if (activeTab.value === 'maintenance') fetchMaintenanceOrders()
    } else {
      ElMessage.error(response.data.message || '登记失败')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '登记失败')
  }
}

async function showRecordsDialog(plan: any) {
  currentPlan.value = plan
  recordsDialogVisible.value = true
  try {
    const [recordsRes, maintenanceRes] = await Promise.all([
      getInspectionRecords(plan.equipment_id),
      getMaintenanceOrders()
    ])
    if (recordsRes.data.code === 200 && maintenanceRes.data.code === 200) {
      const maintenanceRecordIds = new Set(
        maintenanceRes.data.data
          .filter((m: any) => m.inspection_record_id)
          .map((m: any) => m.inspection_record_id)
      )
      planRecords.value = recordsRes.data.data
        .filter((r: any) => r.plan_id === plan.id)
        .map((r: any) => ({ ...r, has_maintenance: maintenanceRecordIds.has(r.id) }))
    }
  } catch (error) {
    ElMessage.error('获取点检记录失败')
  }
}

async function generateMaintenance(record: any) {
  try {
    const response = await generateMaintenanceOrder(record.id)
    if (response.data.code === 200) {
      ElMessage.success('保养工单已生成')
      record.has_maintenance = true
      fetchMaintenanceOrders()
    } else {
      ElMessage.error(response.data.message || '生成失败')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '生成失败')
  }
}

async function completeMaintenance(order: any) {
  try {
    await ElMessageBox.confirm(`确认完成工单「${order.order_no}」吗？`, '确认', { type: 'warning' })
    const response = await updateMaintenanceOrder(order.id, { status: 'completed' })
    if (response.data.code === 200) {
      ElMessage.success('工单已完成')
      fetchMaintenanceOrders()
    }
  } catch (error: any) {
    if (error !== 'cancel') ElMessage.error('操作失败')
  }
}

async function handleDeletePlan(plan: any) {
  try {
    await ElMessageBox.confirm('确定要删除该点检计划吗？', '确认', { type: 'warning' })
    const response = await deleteInspectionPlan(plan.id)
    if (response.data.code === 200) {
      ElMessage.success('删除成功')
      fetchPlans()
    }
  } catch (error: any) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

function getDueClass(plan: any) {
  if (isOverdue(plan)) return 'overdue-text'
  if (isDueSoon(plan)) return 'due-soon-text'
  return ''
}

function getPlanStatusType(plan: any) {
  if (isOverdue(plan)) return 'danger'
  if (isDueSoon(plan)) return 'warning'
  return 'success'
}

function getPlanStatusText(plan: any) {
  if (isOverdue(plan)) return '已逾期'
  if (isDueSoon(plan)) return '待点检'
  return '正常'
}

function getEquipmentStatusType(status: string) {
  const map: Record<string, string> = {
    normal: 'success',
    abnormal: 'danger',
    fault: 'danger',
    maintenance: 'warning'
  }
  return map[status] || 'info'
}

function getEquipmentStatusText(status: string) {
  const map: Record<string, string> = {
    normal: '正常',
    abnormal: '异常',
    fault: '故障',
    maintenance: '保养中'
  }
  return map[status] || status || '-'
}

function getMaintenanceStatusType(status: string) {
  const map: Record<string, string> = {
    pending: 'warning',
    completed: 'success',
    in_progress: 'primary'
  }
  return map[status] || 'info'
}

function getMaintenanceStatusText(status: string) {
  const map: Record<string, string> = {
    pending: '待处理',
    completed: '已完成',
    in_progress: '进行中'
  }
  return map[status] || status
}

function formatDate(dateStr: string) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

onMounted(async () => {
  await fetchPlans()
  await fetchEquipments()
  fetchMaintenanceOrders()
})
</script>

<style scoped>
.inspection-tabs {
  margin-top: 0;
}

.equipment-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.equipment-name {
  font-weight: 500;
}

.overdue-text {
  color: var(--color-danger);
  font-weight: 600;
}

.due-soon-text {
  color: var(--color-warning);
  font-weight: 500;
}

.generated-text {
  color: var(--color-text-secondary);
  font-size: 12px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.filter-section {
  display: flex;
  gap: 12px;
}
</style>
