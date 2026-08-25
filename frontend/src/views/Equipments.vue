<template>
  <div class="equipments-page">
    <div class="page-header">
      <h2>设备管理 Equipment Management</h2>
    </div>

    <div class="card">
      <div class="toolbar">
        <div class="filter-section">
          <el-input 
            v-model="searchKeyword" 
            placeholder="搜索设备名称或编码" 
            style="width: 260px" 
            :prefix-icon="Search" 
            clearable 
            @clear="fetchEquipments" 
            @keyup.enter="fetchEquipments" 
          />
          <el-button type="primary" :icon="Search" @click="fetchEquipments">搜索</el-button>
        </div>
        <el-button type="primary" :icon="Plus" @click="showAddDialog">新增设备</el-button>
      </div>

      <el-table :data="equipments" v-loading="loading" stripe style="width: 100%" class="data-table">
        <el-table-column prop="code" label="设备编码" width="150" />
        <el-table-column prop="name" label="设备名称" min-width="150" />
        <el-table-column prop="model" label="型号" width="150" />
        <el-table-column prop="line" label="产线" width="120" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="plain">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_maintained_at" label="上次保养时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.last_maintained_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link :icon="Edit" @click="showEditDialog(row)">编辑</el-button>
            <el-button type="danger" link :icon="Delete" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑设备' : '新增设备'" width="600px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" class="dialog-form">
        <el-form-item label="设备编码" prop="code">
          <el-input v-model="form.code" :disabled="isEdit" placeholder="请输入唯一设备编码" />
        </el-form-item>
        <el-form-item label="设备名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入设备名称" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="型号" prop="model">
              <el-input v-model="form.model" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
             <el-form-item label="产线" prop="line">
              <el-input v-model="form.line" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="状态" prop="status">
          <el-radio-group v-model="form.status">
            <el-radio-button value="normal">正常</el-radio-button>
            <el-radio-button value="abnormal">异常</el-radio-button>
            <el-radio-button value="fault">故障</el-radio-button>
            <el-radio-button value="maintenance">保养中</el-radio-button>
          </el-radio-group>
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
import { Search, Plus, Edit, Delete } from '@element-plus/icons-vue'
import api from '../api'

const equipments = ref<any[]>([])
const loading = ref(false)
const searchKeyword = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const submitLoading = ref(false)
const formRef = ref()

const form = reactive({
  id: 0,
  code: '',
  name: '',
  model: '',
  line: '',
  status: 'normal'
})

const rules = {
  code: [{ required: true, message: '请输入设备编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }]
}

async function fetchEquipments() {
  loading.value = true
  try {
    const params: Record<string, string> = {}
    if (searchKeyword.value.trim()) {
      params.keyword = searchKeyword.value.trim()
    }
    const response = await api.get('/equipments', { params })
    if (response.data.code === 200) {
      equipments.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取设备列表失败')
  } finally {
    loading.value = false
  }
}

function showAddDialog() {
  isEdit.value = false
  Object.assign(form, { id: 0, code: '', name: '', model: '', line: '', status: 'normal' })
  dialogVisible.value = true
}

// Writable fields the backend accepts for equipments
const EQUIPMENT_WRITABLE_FIELDS = ['code', 'name', 'model', 'line', 'status']

function buildEquipmentPayload() {
  const payload: Record<string, any> = {}
  for (const key of EQUIPMENT_WRITABLE_FIELDS) {
    const val = (form as any)[key]
    if (val !== undefined) payload[key] = val
  }
  return payload
}

function showEditDialog(row: any) {
  isEdit.value = true
  Object.assign(form, {
    id: row.id,
    code: row.code,
    name: row.name,
    model: row.model ?? '',
    line: row.line ?? '',
    status: row.status ?? 'normal'
  })
  dialogVisible.value = true
}

async function handleSubmit() {
  await formRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submitLoading.value = true
    try {
      const apiMethod = isEdit.value ? api.put : api.post
      const url = isEdit.value ? `/equipments/${form.id}` : '/equipments'
      const payload = buildEquipmentPayload()
      const response = await apiMethod(url, payload)
      if (response.data.code === 200) {
        ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
        dialogVisible.value = false
        fetchEquipments()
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

async function handleDelete(row: any) {
  await ElMessageBox.confirm('确定要删除该设备吗？', '确认', { type: 'warning' })
  try {
    const response = await api.delete(`/equipments/${row.id}`)
    if (response.data.code === 200) {
      ElMessage.success('删除成功')
      fetchEquipments()
    } else {
      ElMessage.error(response.data.message)
    }
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

function getStatusType(status: string) {
  const map: Record<string, string> = {
    normal: 'success',
    abnormal: 'danger',
    fault: 'danger',
    maintenance: 'warning'
  }
  return map[status] || 'info'
}

function getStatusText(status: string) {
  const map: Record<string, string> = {
    normal: '正常',
    abnormal: '异常',
    fault: '故障',
    maintenance: '保养中'
  }
  return map[status] || status
}

function formatDate(dateStr: string) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

onMounted(fetchEquipments)
</script>
