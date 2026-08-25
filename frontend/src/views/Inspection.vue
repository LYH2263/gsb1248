<template>
  <div class="inspection-page">
    <div class="page-header">
      <h2>设备点检 Equipment Inspection</h2>
    </div>

    <!-- 点检计划列表 -->
    <div class="card">
      <div class="toolbar">
        <div class="filter-section">
          <el-select
            v-model="filterEquipmentId"
            placeholder="按设备筛选"
            clearable
            style="width: 220px"
            @change="fetchPlans"
          >
            <el-option
              v-for="e in equipments"
              :key="e.id"
              :label="`${e.code} ${e.name}`"
              :value="e.id"
            />
          </el-select>
          <el-button type="primary" :icon="Refresh" @click="refreshAll">刷新</el-button>
        </div>
      </div>

      <el-table :data="plans" v-loading="loading" stripe style="width: 100%" class="data-table">
        <el-table-column label="设备" min-width="160">
          <template #default="{ row }">
            {{ row.equipment ? `${row.equipment.code} ${row.equipment.name}` : row.equipment_id }}
          </template>
        </el-table-column>
        <el-table-column prop="cycle_days" label="周期(天)" width="100" />
        <el-table-column label="上次点检" width="180">
          <template #default="{ row }">{{ formatDate(row.last_inspected_at) }}</template>
        </el-table-column>
        <el-table-column label="下次到期" width="180">
          <template #default="{ row }">{{ formatDate(row.next_due_at) }}</template>
        </el-table-column>
        <el-table-column label="计划状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.status === 'overdue' ? 'danger' : 'success'" effect="plain">
              {{ row.status === 'overdue' ? '逾期未点检' : '正常' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="设备状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.equipment?.status === 'abnormal' ? 'danger' : 'success'" effect="dark">
              {{ row.equipment?.status === 'abnormal' ? '异常停用' : '正常' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link :icon="Edit" @click="showInspectDialog(row)">登记点检</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 保养工单列表 -->
    <div class="card" style="margin-top: 20px;">
      <div class="toolbar">
        <h4 class="section-title">保养工单 Maintenance Orders</h4>
      </div>
      <el-table :data="maintenanceOrders" stripe style="width: 100%" class="data-table">
        <el-table-column prop="order_no" label="工单号" width="200" />
        <el-table-column label="设备" min-width="160">
          <template #default="{ row }">
            {{ row.equipment ? `${row.equipment.code} ${row.equipment.name}` : row.equipment_id }}
          </template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="180" />
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.status === 'completed' ? 'success' : 'warning'" effect="plain">
              {{ row.status === 'completed' ? '已完成' : '待处理' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.status !== 'completed'"
              type="success"
              link
              @click="handleCompleteOrder(row)"
            >完成保养</el-button>
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 登记点检结果对话框 -->
    <el-dialog v-model="dialogVisible" title="登记点检结果" width="560px">
      <el-form ref="formRef" :model="form" label-width="100px" class="dialog-form">
        <el-form-item label="设备">
          <el-input :value="currentPlan?.equipment ? `${currentPlan.equipment.code} ${currentPlan.equipment.name}` : ''" disabled />
        </el-form-item>
        <el-form-item label="点检结果" required>
          <el-radio-group v-model="form.result">
            <el-radio-button value="normal">正常</el-radio-button>
            <el-radio-button value="abnormal">异常</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="点检情况说明" />
        </el-form-item>
        <el-alert
          v-if="form.result === 'abnormal'"
          type="warning"
          :closable="false"
          show-icon
          title="登记异常后设备将被停用，可据此生成保养工单"
        />
        <el-form-item v-if="form.result === 'abnormal'" label="生成工单" style="margin-top: 12px;">
          <el-switch v-model="form.generateMaintenance" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Edit } from '@element-plus/icons-vue'
import api from '../api'
import {
  fetchInspectionPlans,
  createInspectionRecord,
  fetchMaintenanceOrders,
  createMaintenanceOrder,
  updateMaintenanceOrder
} from '../api/inspection'

const plans = ref<any[]>([])
const maintenanceOrders = ref<any[]>([])
const equipments = ref<any[]>([])
const loading = ref(false)
const submitLoading = ref(false)
const dialogVisible = ref(false)
const filterEquipmentId = ref<number | undefined>(undefined)
const formRef = ref()
const currentPlan = ref<any>(null)

const form = reactive({
  result: 'normal',
  remark: '',
  generateMaintenance: true
})

async function fetchEquipments() {
  const res = await api.get('/equipments')
  if (res.data.code === 200) equipments.value = res.data.data
}

async function fetchPlans() {
  loading.value = true
  try {
    const res = await fetchInspectionPlans(filterEquipmentId.value)
    if (res.data.code === 200) plans.value = res.data.data
  } catch (error) {
    ElMessage.error('获取点检计划失败')
  } finally {
    loading.value = false
  }
}

async function fetchOrders() {
  const res = await fetchMaintenanceOrders()
  if (res.data.code === 200) maintenanceOrders.value = res.data.data
}

async function refreshAll() {
  await Promise.all([fetchPlans(), fetchOrders(), fetchEquipments()])
}

function showInspectDialog(row: any) {
  currentPlan.value = row
  Object.assign(form, { result: 'normal', remark: '', generateMaintenance: true })
  dialogVisible.value = true
}

async function handleSubmit() {
  if (!currentPlan.value) return
  submitLoading.value = true
  try {
    const res = await createInspectionRecord({
      plan_id: currentPlan.value.id,
      equipment_id: currentPlan.value.equipment_id,
      result: form.result,
      remark: form.remark
    })
    if (res.data.code === 200) {
      // 异常且勾选生成工单 → 生成保养工单
      if (form.result === 'abnormal' && form.generateMaintenance) {
        await createMaintenanceOrder({
          equipment_id: currentPlan.value.equipment_id,
          inspection_record_id: res.data.data.id,
          description: form.remark || '点检异常自动生成保养工单'
        })
        ElMessage.success('点检登记完成，已生成保养工单')
      } else {
        ElMessage.success('点检登记成功')
      }
      dialogVisible.value = false
      refreshAll()
    } else {
      ElMessage.error(res.data.message || '操作失败')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.message || '网络错误，请稍后重试')
  } finally {
    submitLoading.value = false
  }
}

async function handleCompleteOrder(row: any) {
  await ElMessageBox.confirm('确认该保养工单已完成？设备将恢复正常并可再次投产。', '确认', { type: 'warning' })
    .catch(() => Promise.reject('cancel'))
  try {
    const res = await updateMaintenanceOrder(row.id, 'completed')
    if (res.data.code === 200) {
      ElMessage.success('保养完成，设备已恢复正常')
      refreshAll()
    } else {
      ElMessage.error(res.data.message)
    }
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('操作失败')
  }
}

function formatDate(dateStr: string) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

onMounted(refreshAll)
</script>

<style scoped>
.section-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}
</style>
