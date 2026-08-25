<template>
  <div class="inspection-page">
    <div class="page-header">
      <h2>设备点检 Equipment Inspection</h2>
    </div>

    <!-- 点检计划 -->
    <div class="card">
      <div class="toolbar">
        <div class="filter-section">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索设备名称或编码"
            style="width: 260px"
            :prefix-icon="Search"
            clearable
            @clear="fetchPlans"
            @keyup.enter="fetchPlans"
          />
          <el-button type="primary" :icon="Search" @click="fetchPlans">搜索</el-button>
        </div>
        <el-button type="primary" :icon="Plus" @click="showPlanDialog()">新增点检计划</el-button>
      </div>

      <el-table :data="plans" v-loading="planLoading" stripe style="width: 100%" class="data-table">
        <el-table-column label="设备编码" width="120">
          <template #default="{ row }">{{ row.equipment?.code || '-' }}</template>
        </el-table-column>
        <el-table-column label="设备名称" min-width="130">
          <template #default="{ row }">{{ row.equipment?.name || '-' }}</template>
        </el-table-column>
        <el-table-column label="产线" width="100">
          <template #default="{ row }">{{ row.equipment?.line || '-' }}</template>
        </el-table-column>
        <el-table-column prop="cycle_days" label="点检周期(天)" width="120" />
        <el-table-column label="设备状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getEquipmentStatusType(row.equipment_status)" effect="plain" size="small">
              {{ getEquipmentStatusText(row.equipment_status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="上次点检" width="170">
          <template #default="{ row }">{{ formatDate(row.last_inspected_at) }}</template>
        </el-table-column>
        <el-table-column label="下次到期" width="170">
          <template #default="{ row }">
            <span :class="{ 'overdue-text': row.plan_status === 'overdue' }">
              {{ formatDate(row.next_due_at) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="点检状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.plan_status === 'overdue' ? 'danger' : 'success'" effect="plain" size="small">
              {{ row.plan_status === 'overdue' ? '已逾期' : '正常' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="300" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link :icon="CircleCheck" @click="showCheckDialog(row)">点检登记</el-button>
            <el-button type="primary" link :icon="Document" @click="showRecordsDialog(row)">点检记录</el-button>
            <el-button type="warning" link :icon="Tools"
              :disabled="row.equipment_status !== 'abnormal' && row.latest_result !== 'abnormal'"
              @click="showMaintenanceDialog(row)">生成保养工单</el-button>
            <el-button type="primary" link :icon="Edit" @click="showPlanDialog(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 保养工单 -->
    <div class="card u-mt-16">
      <div class="card-header">
        <div class="card-title">保养工单 Maintenance Orders</div>
        <el-button :icon="Refresh" @click="fetchMaintenanceOrders">刷新</el-button>
      </div>
      <el-table :data="maintenanceOrders" v-loading="orderLoading" stripe style="width: 100%" class="data-table">
        <el-table-column prop="order_no" label="工单编号" width="180" />
        <el-table-column label="设备" min-width="140">
          <template #default="{ row }">{{ row.equipment?.name || '-' }}（{{ row.equipment?.code || '-' }}）</template>
        </el-table-column>
        <el-table-column prop="description" label="保养内容" min-width="200" show-overflow-tooltip />
        <el-table-column prop="assignee" label="负责人" width="100">
          <template #default="{ row }">{{ row.assignee || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getOrderStatusType(row.status)" effect="plain" size="small">
              {{ getOrderStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="170">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="完成时间" width="170">
          <template #default="{ row }">{{ formatDate(row.completed_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status !== 'completed'" type="success" link :icon="CircleCheck"
              @click="completeOrder(row)">完成保养</el-button>
            <span v-else class="done-text">已完成</span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 新增/编辑点检计划 -->
    <el-dialog v-model="planDialogVisible" :title="planForm.id ? '编辑点检计划' : '新增点检计划'" width="520px">
      <el-form ref="planFormRef" :model="planForm" :rules="planRules" label-width="100px" class="dialog-form">
        <el-form-item label="设备" prop="equipment_id">
          <el-select v-model="planForm.equipment_id" placeholder="选择设备" style="width: 100%"
            :disabled="!!planForm.id" :loading="baseLoading">
            <el-option v-for="e in equipmentOptions" :key="e.id"
              :label="`${e.name}（${e.code}）`" :value="e.id" :disabled="!!planForm.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="点检周期" prop="cycle_days">
          <el-input-number v-model="planForm.cycle_days" :min="1" :max="365" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="planForm.remark" type="textarea" :rows="2" placeholder="点检要求或备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="planDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="submitPlan">确定</el-button>
      </template>
    </el-dialog>

    <!-- 点检登记 -->
    <el-dialog v-model="checkDialogVisible" title="点检登记" width="520px">
      <el-form ref="checkFormRef" :model="checkForm" :rules="checkRules" label-width="100px" class="dialog-form">
        <el-form-item label="设备">
          <el-input :model-value="currentPlan?.equipment ? `${currentPlan.equipment.name}（${currentPlan.equipment.code}）` : ''" disabled />
        </el-form-item>
        <el-form-item label="点检结果" prop="result">
          <el-radio-group v-model="checkForm.result">
            <el-radio-button value="normal">正常</el-radio-button>
            <el-radio-button value="abnormal">异常</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="点检人">
          <el-input v-model="checkForm.inspector" placeholder="默认为当前登录用户" />
        </el-form-item>
        <el-form-item label="情况备注">
          <el-input v-model="checkForm.remark" type="textarea" :rows="3" placeholder="异常时请描述异常现象" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="checkDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="submitCheck">提交点检</el-button>
      </template>
    </el-dialog>

    <!-- 点检记录 -->
    <el-dialog v-model="recordsDialogVisible" title="点检记录" width="700px">
      <el-table :data="records" v-loading="recordsLoading" size="small" border>
        <el-table-column label="点检时间" width="170">
          <template #default="{ row }">{{ formatDate(row.inspected_at) }}</template>
        </el-table-column>
        <el-table-column label="结果" width="90">
          <template #default="{ row }">
            <el-tag :type="row.result === 'normal' ? 'success' : 'danger'" size="small">
              {{ row.result === 'normal' ? '正常' : '异常' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="inspector" label="点检人" width="100">
          <template #default="{ row }">{{ row.inspector || '-' }}</template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" show-overflow-tooltip>
          <template #default="{ row }">{{ row.remark || '-' }}</template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="recordsDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 生成保养工单 -->
    <el-dialog v-model="maintenanceDialogVisible" title="生成保养工单" width="520px">
      <el-form ref="maintenanceFormRef" :model="maintenanceForm" label-width="100px" class="dialog-form">
        <el-form-item label="设备">
          <el-input :model-value="currentPlan?.equipment ? `${currentPlan.equipment.name}（${currentPlan.equipment.code}）` : ''" disabled />
        </el-form-item>
        <el-form-item label="保养内容">
          <el-input v-model="maintenanceForm.description" type="textarea" :rows="3" placeholder="请描述保养内容" />
        </el-form-item>
        <el-form-item label="负责人">
          <el-input v-model="maintenanceForm.assignee" placeholder="指派保养负责人" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="maintenanceDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="submitMaintenance">生成工单</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Edit, Refresh, CircleCheck, Document, Tools } from '@element-plus/icons-vue'
import api from '../api'
import {
  getInspectionPlans,
  createInspectionPlan,
  updateInspectionPlan,
  getInspectionRecords,
  createInspectionRecord,
  getMaintenanceOrders,
  createMaintenanceOrder,
  updateMaintenanceOrder
} from '../api/inspection'

const plans = ref<any[]>([])
const allEquipments = ref<any[]>([])
const maintenanceOrders = ref<any[]>([])
const records = ref<any[]>([])

const planLoading = ref(false)
const orderLoading = ref(false)
const recordsLoading = ref(false)
const baseLoading = ref(false)
const submitLoading = ref(false)
const searchKeyword = ref('')

const planDialogVisible = ref(false)
const checkDialogVisible = ref(false)
const recordsDialogVisible = ref(false)
const maintenanceDialogVisible = ref(false)

const planFormRef = ref()
const checkFormRef = ref()
const maintenanceFormRef = ref()

const currentPlan = ref<any>(null)

const planForm = reactive({
  id: 0,
  equipment_id: null as number | null,
  cycle_days: 7,
  remark: ''
})

const planRules = {
  equipment_id: [{ required: true, message: '请选择设备', trigger: 'change' }],
  cycle_days: [{ required: true, message: '请输入点检周期', trigger: 'blur' }]
}

const checkForm = reactive({
  plan_id: 0,
  result: 'normal',
  inspector: '',
  remark: ''
})

const checkRules = {
  result: [{ required: true, message: '请选择点检结果', trigger: 'change' }]
}

const maintenanceForm = reactive({
  plan_id: 0,
  inspection_record_id: null as number | null,
  description: '',
  assignee: ''
})

// 已有计划的设备不可再选
const equipmentOptions = computed(() => {
  const plannedIds = new Set(plans.value.map((p: any) => p.equipment_id))
  return allEquipments.value.filter((e: any) => planForm.id || !plannedIds.has(e.id))
})

async function fetchPlans() {
  planLoading.value = true
  try {
    const params: Record<string, string> = {}
    if (searchKeyword.value.trim()) params.keyword = searchKeyword.value.trim()
    const response = await getInspectionPlans(params)
    if (response.data.code === 200) {
      plans.value = response.data.data
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '获取点检计划失败')
  } finally {
    planLoading.value = false
  }
}

async function fetchEquipments() {
  baseLoading.value = true
  try {
    const response = await api.get('/equipments')
    if (response.data.code === 200) {
      allEquipments.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取设备列表失败')
  } finally {
    baseLoading.value = false
  }
}

async function fetchMaintenanceOrders() {
  orderLoading.value = true
  try {
    const response = await getMaintenanceOrders()
    if (response.data.code === 200) {
      maintenanceOrders.value = response.data.data
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '获取保养工单失败')
  } finally {
    orderLoading.value = false
  }
}

function showPlanDialog(row?: any) {
  if (row) {
    Object.assign(planForm, {
      id: row.id,
      equipment_id: row.equipment_id,
      cycle_days: row.cycle_days,
      remark: row.remark || ''
    })
  } else {
    Object.assign(planForm, { id: 0, equipment_id: null, cycle_days: 7, remark: '' })
  }
  planDialogVisible.value = true
}

async function submitPlan() {
  await planFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submitLoading.value = true
    try {
      const payload = {
        equipment_id: planForm.equipment_id,
        cycle_days: planForm.cycle_days,
        remark: planForm.remark
      }
      const response = planForm.id
        ? await updateInspectionPlan(planForm.id, { cycle_days: planForm.cycle_days, remark: planForm.remark })
        : await createInspectionPlan(payload)
      if (response.data.code === 200) {
        ElMessage.success(planForm.id ? '更新成功' : '创建成功')
        planDialogVisible.value = false
        fetchPlans()
      } else {
        ElMessage.error(response.data.message || '操作失败')
      }
    } catch (error: any) {
      ElMessage.error(error.response?.data?.message || '网络错误，请稍后重试')
    } finally {
      submitLoading.value = false
    }
  })
}

function showCheckDialog(row: any) {
  currentPlan.value = row
  Object.assign(checkForm, { plan_id: row.id, result: 'normal', inspector: '', remark: '' })
  checkDialogVisible.value = true
}

async function submitCheck() {
  await checkFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submitLoading.value = true
    try {
      const response = await createInspectionRecord({
        plan_id: checkForm.plan_id,
        result: checkForm.result,
        inspector: checkForm.inspector || undefined,
        remark: checkForm.remark || undefined
      })
      if (response.data.code === 200) {
        ElMessage.success('点检登记成功')
        checkDialogVisible.value = false
        await Promise.all([fetchPlans(), fetchEquipments()])
        if (checkForm.result === 'abnormal') {
          try {
            await ElMessageBox.confirm('本次点检结果为异常，是否立即生成保养工单？', '提示', {
              type: 'warning',
              confirmButtonText: '生成工单',
              cancelButtonText: '稍后处理'
            })
            showMaintenanceDialog(currentPlan.value, response.data.data?.id)
          } catch (cancel) {
            // 用户选择稍后处理
          }
        }
      } else {
        ElMessage.error(response.data.message || '操作失败')
      }
    } catch (error: any) {
      ElMessage.error(error.response?.data?.message || '网络错误，请稍后重试')
    } finally {
      submitLoading.value = false
    }
  })
}

async function showRecordsDialog(row: any) {
  currentPlan.value = row
  recordsDialogVisible.value = true
  recordsLoading.value = true
  try {
    const response = await getInspectionRecords({ plan_id: row.id })
    if (response.data.code === 200) {
      records.value = response.data.data
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '获取点检记录失败')
  } finally {
    recordsLoading.value = false
  }
}

function showMaintenanceDialog(row: any, recordId?: number) {
  currentPlan.value = row
  Object.assign(maintenanceForm, {
    plan_id: row.id,
    inspection_record_id: recordId ?? null,
    description: recordId ? checkForm.remark || '' : '',
    assignee: ''
  })
  maintenanceDialogVisible.value = true
}

async function submitMaintenance() {
  submitLoading.value = true
  try {
    const payload: Record<string, any> = {
      equipment_id: currentPlan.value.equipment_id,
      description: maintenanceForm.description || undefined,
      assignee: maintenanceForm.assignee || undefined
    }
    if (maintenanceForm.inspection_record_id) {
      payload.inspection_record_id = maintenanceForm.inspection_record_id
    }
    const response = await createMaintenanceOrder(payload)
    if (response.data.code === 200) {
      ElMessage.success('保养工单已生成')
      maintenanceDialogVisible.value = false
      fetchMaintenanceOrders()
    } else {
      ElMessage.error(response.data.message || '操作失败')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '网络错误，请稍后重试')
  } finally {
    submitLoading.value = false
  }
}

async function completeOrder(row: any) {
  try {
    await ElMessageBox.confirm(`确认工单 ${row.order_no} 的保养已完成？完成后设备将恢复正常状态。`, '确认', {
      type: 'warning'
    })
    const response = await updateMaintenanceOrder(row.id, { status: 'completed' })
    if (response.data.code === 200) {
      ElMessage.success('工单已完成')
      await Promise.all([fetchMaintenanceOrders(), fetchPlans(), fetchEquipments()])
    } else {
      ElMessage.error(response.data.message || '操作失败')
    }
  } catch (error: any) {
    if (error !== 'cancel' && error?.response) {
      ElMessage.error(error.response?.data?.message || '操作失败')
    }
  }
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

function getOrderStatusType(status: string) {
  const map: Record<string, string> = {
    pending: 'warning',
    in_progress: 'primary',
    completed: 'success'
  }
  return map[status] || 'info'
}

function getOrderStatusText(status: string) {
  const map: Record<string, string> = {
    pending: '待处理',
    in_progress: '进行中',
    completed: '已完成'
  }
  return map[status] || status
}

function formatDate(dateStr: string) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchPlans()
  fetchEquipments()
  fetchMaintenanceOrders()
})
</script>

<style scoped>
.overdue-text {
  color: var(--color-danger);
  font-weight: 600;
}

.done-text {
  color: var(--color-text-secondary);
}
</style>
