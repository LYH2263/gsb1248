<template>
  <div class="orders-page">
    <div class="page-header">
      <h2>生产记录 Production Records</h2>
    </div>

    <div class="card">
      <div class="toolbar">
        <div class="filter-section">
          <el-input 
            v-model="searchKeyword" 
            placeholder="搜索订单编号" 
            style="width: 220px" 
            :prefix-icon="Search" 
            clearable 
            @clear="fetchOrders" 
            @keyup.enter="fetchOrders" 
          />
          <el-select v-model="statusFilter" placeholder="订单状态" clearable style="width: 150px" @change="fetchOrders">
            <el-option label="待处理" value="pending" />
            <el-option label="进行中" value="in_progress" />
            <el-option label="已完成" value="completed" />
          </el-select>
          <el-button type="primary" :icon="Search" @click="fetchOrders">搜索</el-button>
        </div>
        <el-button type="primary" :icon="Plus" @click="showAddDialog">新增订单</el-button>
      </div>

      <el-table :data="orders" v-loading="loading" stripe style="width: 100%" class="data-table">
        <el-table-column prop="order_no" label="订单编号" width="160" />
        <el-table-column label="产品" width="150" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.product?.name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="planned_qty" label="计划数量" width="100" />
        <el-table-column prop="completed_qty" label="完成数量" width="100" />
        <el-table-column label="完成率" width="120">
          <template #default="{ row }">
             <el-progress 
                :percentage="row.planned_qty ? Math.min(100, Math.round((row.completed_qty / row.planned_qty) * 100)) : 0" 
                :status="row.status === 'completed' ? 'success' : ''"
             />
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="plain">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.start_time) }}
          </template>
        </el-table-column>
        <el-table-column prop="due_time" label="截止时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.due_time) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="showDetailDialog(row)">详情</el-button>
            <el-button type="primary" link @click="showProcessDialog(row)">工序</el-button>
            <el-button type="warning" link @click="showExceptionDialog(row)">异常</el-button>
            <el-button type="primary" link @click="showEditDialog(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- Order Dialog -->
    <el-dialog v-model="orderDialogVisible" :title="isEdit ? '编辑订单' : '新增订单'" width="600px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" class="dialog-form">
        <el-form-item label="订单编号" prop="order_no">
          <el-input v-model="form.order_no" :disabled="isEdit" placeholder="请输入订单编号" />
        </el-form-item>
        <el-form-item label="产品" prop="product_id">
          <el-select v-model="form.product_id" placeholder="选择产品" style="width: 100%">
            <el-option v-for="p in products" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划数量" prop="planned_qty">
              <el-input-number v-model="form.planned_qty" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
               <el-select v-model="form.status" style="width: 100%">
                <el-option label="待处理" value="pending" />
                <el-option label="进行中" value="in_progress" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
             <el-form-item label="开始时间" prop="start_time">
              <el-date-picker v-model="form.start_time" type="datetime" placeholder="选择开始时间" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="截止时间" prop="due_time">
              <el-date-picker v-model="form.due_time" type="datetime" placeholder="选择截止时间" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="orderDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- Detail Dialog -->
    <el-dialog v-model="detailDialogVisible" title="订单详情" width="700px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="订单编号">{{ currentOrder?.order_no }}</el-descriptions-item>
        <el-descriptions-item label="产品">{{ currentOrder?.product?.name }}</el-descriptions-item>
        <el-descriptions-item label="计划数量">{{ currentOrder?.planned_qty }}</el-descriptions-item>
        <el-descriptions-item label="完成数量">{{ currentOrder?.completed_qty }}</el-descriptions-item>
        <el-descriptions-item label="状态">
           <el-tag :type="getStatusType(currentOrder?.status)" size="small">
              {{ getStatusText(currentOrder?.status) }}
            </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="完成率">
          {{ currentOrder?.planned_qty ? ((currentOrder?.completed_qty / currentOrder?.planned_qty) * 100).toFixed(1) + '%' : '0%' }}
        </el-descriptions-item>
      </el-descriptions>
      
      <div class="detail-section">
        <h4 class="section-title">工序记录</h4>
        <el-table :data="processRecords" size="small" border>
          <el-table-column prop="process_name" label="工序名称" />
          <el-table-column prop="good_qty" label="合格数" />
          <el-table-column prop="defect_qty" label="次品数" />
          <el-table-column prop="remark" label="备注" show-overflow-tooltip />
        </el-table>
      </div>
      
      <div class="detail-section">
        <h4 class="section-title">异常记录</h4>
        <el-table :data="exceptions" size="small" border>
          <el-table-column prop="type" label="异常类型" />
          <el-table-column prop="severity" label="严重程度">
             <template #default="{ row }">
                <el-tag :type="row.severity === 'high' ? 'danger' : row.severity === 'medium' ? 'warning' : 'info'" size="small">{{ row.severity }}</el-tag>
             </template>
          </el-table-column>
          <el-table-column prop="description" label="描述" show-overflow-tooltip />
          <el-table-column prop="status" label="状态">
            <template #default="{ row }">
              <el-tag :type="row.status === 'resolved' ? 'success' : 'warning'" size="small">
                {{ row.status === 'resolved' ? '已解决' : '待处理' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-dialog>

    <!-- Process Dialog -->
    <el-dialog v-model="processDialogVisible" title="工序记录" width="500px">
      <el-form ref="processFormRef" :model="processForm" label-width="100px" class="dialog-form">
        <el-form-item label="工序名称" required>
          <el-input v-model="processForm.process_name" placeholder="如：组装、检测" />
        </el-form-item>
        <el-form-item label="设备" required>
          <el-select v-model="processForm.equipment_id" placeholder="选择设备" style="width: 100%">
            <el-option
              v-for="e in availableEquipments"
              :key="e.id"
              :label="e.name"
              :value="e.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="员工" required>
          <el-select v-model="processForm.employee_id" placeholder="选择员工" style="width: 100%">
            <el-option v-for="emp in employees" :key="emp.id" :label="emp.name" :value="emp.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="合格数量">
              <el-input-number v-model="processForm.good_qty" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="次品数量">
              <el-input-number v-model="processForm.defect_qty" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注">
          <el-input v-model="processForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="processDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitProcess">提交</el-button>
      </template>
    </el-dialog>

    <!-- Exception Dialog -->
    <el-dialog v-model="exceptionDialogVisible" title="上报异常" width="500px">
      <el-form ref="exceptionFormRef" :model="exceptionForm" :rules="exceptionRules" label-width="100px" class="dialog-form">
        <el-form-item label="异常类型" prop="type">
          <el-select v-model="exceptionForm.type" placeholder="选择异常类型" style="width: 100%">
            <el-option label="设备故障" value="设备故障" />
            <el-option label="物料问题" value="物料问题" />
            <el-option label="工艺异常" value="工艺异常" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="严重程度" prop="severity">
          <el-select v-model="exceptionForm.severity" style="width: 100%">
            <el-option label="低" value="low" />
            <el-option label="中" value="medium" />
            <el-option label="高" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常描述" prop="description">
          <el-input v-model="exceptionForm.description" type="textarea" :rows="3" placeholder="请详细描述异常情况..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="exceptionDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitException">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Plus } from '@element-plus/icons-vue'
import api from '../api'

const orders = ref<any[]>([])
const products = ref<any[]>([])
const equipments = ref<any[]>([])
const availableEquipments = computed(() =>
  equipments.value.filter(e => e.status !== 'abnormal')
)
const employees = ref<any[]>([])
const processRecords = ref<any[]>([])
const exceptions = ref<any[]>([])

const loading = ref(false)
const searchKeyword = ref('')
const statusFilter = ref('')

const orderDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const processDialogVisible = ref(false)
const exceptionDialogVisible = ref(false)

const isEdit = ref(false)
const submitLoading = ref(false)
const formRef = ref()
const processFormRef = ref()
const exceptionFormRef = ref()

const currentOrder = ref<any>(null)

const form = reactive({
  id: 0,
  order_no: '',
  product_id: null as number | null,
  planned_qty: 0,
  status: 'pending',
  start_time: null,
  due_time: null
})

// Writable fields the backend accepts for orders
const ORDER_WRITABLE_FIELDS = ['order_no', 'product_id', 'planned_qty', 'completed_qty', 'status', 'start_time', 'due_time']

function buildOrderPayload() {
  const payload: Record<string, any> = {}
  for (const key of ORDER_WRITABLE_FIELDS) {
    let val = (form as any)[key]
    // Normalise Date objects to ISO strings for backend
    if (val instanceof Date) {
      val = val.toISOString()
    }
    if (val !== undefined && val !== null) {
      payload[key] = val
    }
  }
  return payload
}

const processForm = reactive({
  order_id: 0,
  process_name: '',
  equipment_id: null as number | null,
  employee_id: null as number | null,
  planned_qty: 0,
  good_qty: 0,
  defect_qty: 0,
  remark: ''
})

const exceptionForm = reactive({
  order_id: 0,
  type: '',
  severity: 'medium',
  description: ''
})

const exceptionRules = {
  type: [{ required: true, message: '请选择异常类型', trigger: 'change' }],
  description: [{ required: true, message: '请输入异常描述', trigger: 'blur' }]
}

const rules = {
  order_no: [{ required: true, message: '请输入订单编号', trigger: 'blur' }],
  product_id: [{ required: true, message: '请选择产品', trigger: 'change' }]
}

async function fetchOrders() {
  loading.value = true
  try {
    const response = await api.get('/orders')
    if (response.data.code === 200) {
      let data = response.data.data
      if (statusFilter.value) {
        data = data.filter((o: any) => o.status === statusFilter.value)
      }
      if (searchKeyword.value) {
        data = data.filter((o: any) => o.order_no.includes(searchKeyword.value))
      }
      orders.value = data
    }
  } catch (error) {
    ElMessage.error('获取订单列表失败')
  } finally {
    loading.value = false
  }
}

async function fetchBaseData() {
  const [p, e, emp] = await Promise.all([
    api.get('/products'),
    api.get('/equipments'),
    api.get('/employees')
  ])
  if (p.data.code === 200) products.value = p.data.data
  if (e.data.code === 200) equipments.value = e.data.data
  if (emp.data.code === 200) employees.value = emp.data.data
}

function showAddDialog() {
  isEdit.value = false
  Object.assign(form, { id: 0, order_no: '', product_id: null, planned_qty: 0, status: 'pending', start_time: null, due_time: null })
  orderDialogVisible.value = true
}

function showEditDialog(row: any) {
  isEdit.value = true
  Object.assign(form, {
    id: row.id,
    order_no: row.order_no,
    product_id: row.product_id ?? row.product?.id ?? null,
    planned_qty: row.planned_qty ?? 0,
    status: row.status ?? 'pending',
    start_time: row.start_time ?? null,
    due_time: row.due_time ?? null
  })
  orderDialogVisible.value = true
}

async function showDetailDialog(row: any) {
  currentOrder.value = row
  detailDialogVisible.value = true
  const [pr, ex] = await Promise.all([
    api.get('/process-records'),
    api.get('/exceptions')
  ])
  if (pr.data.code === 200) processRecords.value = pr.data.data.filter((r: any) => r.order_id === row.id)
  if (ex.data.code === 200) exceptions.value = ex.data.data.filter((e: any) => e.order_id === row.id)
}

function showProcessDialog(row: any) {
  Object.assign(processForm, { order_id: row.id, process_name: '', equipment_id: null, employee_id: null, planned_qty: 0, good_qty: 0, defect_qty: 0, remark: '' })
  processDialogVisible.value = true
}

function showExceptionDialog(row: any) {
  Object.assign(exceptionForm, { order_id: row.id, type: '', severity: 'medium', description: '' })
  exceptionDialogVisible.value = true
}

async function handleSubmit() {
  await formRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submitLoading.value = true
    try {
      const apiMethod = isEdit.value ? api.put : api.post
      const url = isEdit.value ? `/orders/${form.id}` : '/orders'
      const response = await apiMethod(url, buildOrderPayload())
      if (response.data.code === 200) {
        ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
        orderDialogVisible.value = false
        fetchOrders()
      } else {
        ElMessage.error(response.data.message || '操作失败')
      }
    } catch (error: any) {
      if (error.response?.data?.message) {
        ElMessage.error(error.response.data.message)
      } else {
        ElMessage.error('网络错误，请稍后重试')
      }
    } finally {
      submitLoading.value = false
    }
  })
}

async function submitProcess() {
  try {
    const response = await api.post('/process-records', processForm)
    if (response.data.code === 200) {
      ElMessage.success('工序记录成功')
      processDialogVisible.value = false
      fetchOrders()
    } else {
      ElMessage.error(response.data.message || '操作失败')
    }
  } catch (error: any) {
    if (error.response?.data?.message) {
      ElMessage.error(error.response.data.message)
    } else {
      ElMessage.error('网络错误，请稍后重试')
    }
  }
}

async function submitException() {
  await exceptionFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    try {
      const response = await api.post('/exceptions', exceptionForm)
      if (response.data.code === 200) {
        ElMessage.success('异常上报成功')
        exceptionDialogVisible.value = false
      } else {
        ElMessage.error(response.data.message || '操作失败')
      }
    } catch (error: any) {
      if (error.response?.data?.message) {
        ElMessage.error(error.response.data.message)
      } else {
        ElMessage.error('网络错误，请稍后重试')
      }
    }
  })
}

function getStatusType(status: string) {
  const map: Record<string, string> = {
    pending: 'warning',
    in_progress: 'primary',
    completed: 'success'
  }
  return map[status] || 'info'
}

function getStatusText(status: string) {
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
  fetchOrders()
  fetchBaseData()
})
</script>

<style scoped>
.detail-section {
    margin-top: 24px;
}
.section-title {
    margin-bottom: 12px;
    font-size: 16px;
    font-weight: 600;
    color: var(--color-text-primary);
    border-left: 3px solid var(--color-primary);
    padding-left: 8px;
}
</style>
