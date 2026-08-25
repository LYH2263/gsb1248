<template>
  <div class="inspection-page">
    <div class="page-header">
      <h2>设备点检 Equipment Inspection</h2>
    </div>

    <div class="card">
      <div class="toolbar">
        <div class="filter-section">
          <el-select v-model="equipmentFilter" placeholder="全部设备" clearable style="width: 220px" @change="fetchPlans">
            <el-option v-for="e in equipments" :key="e.id" :label="`${e.name} (${e.code})`" :value="e.id" />
          </el-select>
          <el-button type="primary" :icon="Refresh" @click="refreshAll">刷新</el-button>
        </div>
        <el-button type="primary" :icon="Plus" @click="showPlanDialog">新增点检计划</el-button>
      </div>

      <el-table :data="plans" v-loading="plansLoading" stripe style="width: 100%" class="data-table">
        <el-table-column label="设备编码" width="120">
          <template #default="{ row }">{{ row.equipment?.code || '-' }}</template>
        </el-table-column>
        <el-table-column label="设备名称" min-width="140">
          <template #default="{ row }">{{ row.equipment?.name || '-' }}</template>
        </el-table-column>
        <el-table-column label="产线" width="100">
          <template #default="{ row }">{{ row.equipment?.line || '-' }}</template>
        </el-table-column>
        <el-table-column prop="cycle_days" label="周期(天)" width="90" />
        <el-table-column label="上次点检" width="170">
          <template #default="{ row }">{{ formatDate(row.last_inspected_at) }}</template>
        </el-table-column>
        <el-table-column label="下次到期" width="170">
          <template #default="{ row }">{{ formatDate(row.next_due_at) }}</template>
        </el-table-column>
        <el-table-column label="点检状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.is_overdue ? 'danger' : 'success'" effect="plain">
              {{ row.is_overdue ? '逾期未点检' : '正常' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="设备状态" width="110">
          <template #default="{ row }">
            <el-tag :type="getEquipmentStatusType(row.equipment?.status)" effect="plain">
              {{ getEquipmentStatusText(row.equipment?.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link :icon="EditPen" @click="showRecordDialog(row)">登记点检</el-button>
            <el-button
              v-if="row.equipment?.status === 'abnormal'"
              type="warning"
              link
              :icon="Tools"
              @click="showMaintenanceDialog(row)"
            >生成保养工单</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="card u-mt-16">
      <div class="card-header">
        <div class="card-title">保养工单 Maintenance Orders</div>
      </div>
      <el-table :data="maintenanceOrders" v-loading="ordersLoading" stripe style="width: 100%" class="data-table">
        <el-table-column prop="order_no" label="工单号" width="180" />
        <el-table-column label="设备" min-width="140">
          <template #default="{ row }">{{ row.equipment?.name || '-' }}</template>
        </el-table-column>
        <el-table-column prop="description" label="保养内容" min-width="180" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'completed' ? 'success' : 'warning'" effect="plain">
              {{ row.status === 'completed' ? '已完成' : '待处理' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="170">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="完成时间" width="170">
          <template #default="{ row }">{{ formatDate(row.completed_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'pending'"
              type="success"
              link
              :icon="CircleCheck"
              @click="handleCompleteOrder(row)"
            >完成工单</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 新增点检计划 -->
    <el-dialog v-model="planDialogVisible" title="新增点检计划" width="480px">
      <el-form ref="planFormRef" :model="planForm" :rules="planRules" label-width="100px" class="dialog-form">
        <el-form-item label="设备" prop="equipment_id">
          <el-select v-model="planForm.equipment_id" placeholder="选择设备" style="width: 100%">
            <el-option v-for="e in equipmentsWithoutPlan" :key="e.id" :label="`${e.name} (${e.code})`" :value="e.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="周期天数" prop="cycle_days">
          <el-input-number v-model="planForm.cycle_days" :min="1" :max="365" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="planDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleCreatePlan">确定</el-button>
      </template>
    </el-dialog>

    <!-- 登记点检结果 -->
    <el-dialog v-model="recordDialogVisible" title="登记点检结果" width="480px">
      <el-form :model="recordForm" label-width="100px" class="dialog-form">
        <el-form-item label="设备">
          <span>{{ currentPlan?.equipment?.name }} ({{ currentPlan?.equipment?.code }})</span>
        </el-form-item>
        <el-form-item label="点检结果" required>
          <el-radio-group v-model="recordForm.result">
            <el-radio-button value="normal">正常</el-radio-button>
            <el-radio-button value="abnormal">异常</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="recordForm.remark" type="textarea" :rows="3" placeholder="请填写点检情况说明..." />
        </el-form-item>
        <el-alert
          v-if="recordForm.result === 'abnormal'"
          type="warning"
          :closable="false"
          title="登记异常后设备将置为异常停用状态，不可用于新工序记录"
        />
      </el-form>
      <template #footer>
        <el-button @click="recordDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleCreateRecord">确定</el-button>
      </template>
    </el-dialog>

    <!-- 生成保养工单 -->
    <el-dialog v-model="maintenanceDialogVisible" title="生成保养工单" width="480px">
      <el-form :model="maintenanceForm" label-width="100px" class="dialog-form">
        <el-form-item label="设备">
          <span>{{ currentPlan?.equipment?.name }} ({{ currentPlan?.equipment?.code }})</span>
        </el-form-item>
        <el-form-item label="保养内容">
          <el-input v-model="maintenanceForm.description" type="textarea" :rows="3" placeholder="请描述保养内容..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="maintenanceDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleCreateMaintenanceOrder">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, EditPen, Tools, CircleCheck } from '@element-plus/icons-vue'
import api from '../api'
import {
  getInspectionPlans,
  createInspectionPlan,
  createInspectionRecord,
  getMaintenanceOrders,
  createMaintenanceOrder,
  completeMaintenanceOrder,
  type InspectionPlan,
  type MaintenanceOrder
} from '../api/inspection'

const equipments = ref<any[]>([])
const plans = ref<InspectionPlan[]>([])
const maintenanceOrders = ref<MaintenanceOrder[]>([])

const plansLoading = ref(false)
const ordersLoading = ref(false)
const submitLoading = ref(false)
const equipmentFilter = ref<number | null>(null)

const planDialogVisible = ref(false)
const recordDialogVisible = ref(false)
const maintenanceDialogVisible = ref(false)

const planFormRef = ref()
const currentPlan = ref<InspectionPlan | null>(null)

const planForm = reactive({
  equipment_id: null as number | null,
  cycle_days: 7
})

const planRules = {
  equipment_id: [{ required: true, message: '请选择设备', trigger: 'change' }],
  cycle_days: [{ required: true, message: '请输入周期天数', trigger: 'blur' }]
}

const recordForm = reactive({
  result: 'normal' as 'normal' | 'abnormal',
  remark: ''
})

const maintenanceForm = reactive({
  description: ''
})

// 尚无点检计划的设备
const equipmentsWithoutPlan = computed(() => {
  const plannedIds = new Set(plans.value.map(p => p.equipment_id))
  return equipments.value.filter(e => !plannedIds.has(e.id))
})

async function fetchEquipments() {
  try {
    const response = await api.get('/equipments')
    if (response.data.code === 200) {
      equipments.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取设备列表失败')
  }
}

async function fetchPlans() {
  plansLoading.value = true
  try {
    const params = equipmentFilter.value ? { equipment_id: equipmentFilter.value } : undefined
    const response = await getInspectionPlans(params)
    if (response.data.code === 200) {
      plans.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取点检计划失败')
  } finally {
    plansLoading.value = false
  }
}

async function fetchMaintenanceOrders() {
  ordersLoading.value = true
  try {
    const response = await getMaintenanceOrders()
    if (response.data.code === 200) {
      maintenanceOrders.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取保养工单失败')
  } finally {
    ordersLoading.value = false
  }
}

function refreshAll() {
  fetchEquipments()
  fetchPlans()
  fetchMaintenanceOrders()
}

function showPlanDialog() {
  Object.assign(planForm, { equipment_id: null, cycle_days: 7 })
  planDialogVisible.value = true
}

function showRecordDialog(row: InspectionPlan) {
  currentPlan.value = row
  Object.assign(recordForm, { result: 'normal', remark: '' })
  recordDialogVisible.value = true
}

function showMaintenanceDialog(row: InspectionPlan) {
  currentPlan.value = row
  maintenanceForm.description = ''
  maintenanceDialogVisible.value = true
}

async function handleCreatePlan() {
  await planFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submitLoading.value = true
    try {
      const response = await createInspectionPlan({
        equipment_id: planForm.equipment_id!,
        cycle_days: planForm.cycle_days
      })
      if (response.data.code === 200) {
        ElMessage.success('创建成功')
        planDialogVisible.value = false
        fetchPlans()
      } else {
        ElMessage.error(response.data.message || '创建失败')
      }
    } catch (error: any) {
      ElMessage.error(error.response?.data?.message || '网络错误，请稍后重试')
    } finally {
      submitLoading.value = false
    }
  })
}

async function handleCreateRecord() {
  if (!currentPlan.value) return
  submitLoading.value = true
  try {
    const response = await createInspectionRecord({
      plan_id: currentPlan.value.id,
      result: recordForm.result,
      remark: recordForm.remark
    })
    if (response.data.code === 200) {
      ElMessage.success('登记成功')
      recordDialogVisible.value = false
      refreshAll()
    } else {
      ElMessage.error(response.data.message || '登记失败')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '网络错误，请稍后重试')
  } finally {
    submitLoading.value = false
  }
}

async function handleCreateMaintenanceOrder() {
  if (!currentPlan.value) return
  submitLoading.value = true
  try {
    const response = await createMaintenanceOrder({
      equipment_id: currentPlan.value.equipment_id,
      description: maintenanceForm.description
    })
    if (response.data.code === 200) {
      ElMessage.success('保养工单已生成')
      maintenanceDialogVisible.value = false
      fetchMaintenanceOrders()
    } else {
      ElMessage.error(response.data.message || '创建失败')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '网络错误，请稍后重试')
  } finally {
    submitLoading.value = false
  }
}

async function handleCompleteOrder(row: MaintenanceOrder) {
  await ElMessageBox.confirm('完成工单后设备将恢复正常状态，确定完成吗？', '确认', { type: 'warning' })
  try {
    const response = await completeMaintenanceOrder(row.id)
    if (response.data.code === 200) {
      ElMessage.success('工单已完成')
      refreshAll()
    } else {
      ElMessage.error(response.data.message || '操作失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.message || '操作失败')
    }
  }
}

function getEquipmentStatusType(status?: string) {
  const map: Record<string, string> = {
    normal: 'success',
    fault: 'danger',
    maintenance: 'warning',
    abnormal: 'danger'
  }
  return map[status || ''] || 'info'
}

function getEquipmentStatusText(status?: string) {
  const map: Record<string, string> = {
    normal: '正常',
    fault: '故障',
    maintenance: '保养中',
    abnormal: '异常停用'
  }
  return map[status || ''] || status || '-'
}

function formatDate(dateStr?: string | null) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

onMounted(refreshAll)
</script>
