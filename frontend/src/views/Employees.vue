<template>
  <div class="employees-page">
    <div class="page-header">
      <h2>员工管理 Employee Management</h2>
    </div>

    <div class="card">
      <div class="toolbar">
        <div class="filter-section">
          <el-input 
            v-model="searchKeyword" 
            placeholder="搜索员工姓名或编号" 
            style="width: 260px" 
            :prefix-icon="Search" 
            clearable 
            @clear="fetchEmployees" 
            @keyup.enter="fetchEmployees" 
          />
          <el-button type="primary" :icon="Search" @click="fetchEmployees">搜索</el-button>
        </div>
        <el-button type="primary" :icon="Plus" @click="showAddDialog">新增员工</el-button>
      </div>

      <el-table :data="employees" v-loading="loading" stripe style="width: 100%" class="data-table">
        <el-table-column prop="emp_no" label="员工编号" width="150" />
        <el-table-column prop="name" label="员工姓名" min-width="120" />
        <el-table-column prop="team" label="班组" width="150" />
        <el-table-column prop="skill_level" label="技能等级" width="120">
          <template #default="{ row }">
            <el-tag :type="getSkillTagType(row.skill_level)" effect="light">
              {{ row.skill_level }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="联系电话" width="150" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'" effect="plain">
              {{ row.status === 'active' ? '在职' : '离职' }}
            </el-tag>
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

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑员工' : '新增员工'" width="600px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" class="dialog-form">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="员工编号" prop="emp_no">
              <el-input v-model="form.emp_no" :disabled="isEdit" placeholder="请输入编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="技能等级" prop="skill_level">
              <el-select v-model="form.skill_level" style="width: 100%">
                <el-option label="初级" value="初级" />
                <el-option label="中级" value="中级" />
                <el-option label="高级" value="高级" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="员工姓名" prop="name">
          <el-input v-model="form.name" placeholder="请输入姓名" />
        </el-form-item>
        <el-form-item label="班组" prop="team">
          <el-input v-model="form.team" />
        </el-form-item>
        <el-form-item label="联系电话" prop="phone">
          <el-input v-model="form.phone" />
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-radio-group v-model="form.status">
            <el-radio value="active">在职</el-radio>
            <el-radio value="inactive">离职</el-radio>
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

const employees = ref<any[]>([])
const loading = ref(false)
const searchKeyword = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const submitLoading = ref(false)
const formRef = ref()

const form = reactive({
  id: 0,
  emp_no: '',
  name: '',
  team: '',
  skill_level: '初级',
  phone: '',
  status: 'active'
})

const rules = {
  emp_no: [{ required: true, message: '请输入员工编号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入员工姓名', trigger: 'blur' }]
}

async function fetchEmployees() {
  loading.value = true
  try {
    const params: Record<string, string> = {}
    if (searchKeyword.value.trim()) {
      params.keyword = searchKeyword.value.trim()
    }
    const response = await api.get('/employees', { params })
    if (response.data.code === 200) {
      employees.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取员工列表失败')
  } finally {
    loading.value = false
  }
}

function showAddDialog() {
  isEdit.value = false
  Object.assign(form, { id: 0, emp_no: '', name: '', team: '', skill_level: '初级', phone: '', status: 'active' })
  dialogVisible.value = true
}

// Writable fields the backend accepts for employees
const EMPLOYEE_WRITABLE_FIELDS = ['emp_no', 'name', 'team', 'skill_level', 'phone', 'status']

function buildEmployeePayload() {
  const payload: Record<string, any> = {}
  for (const key of EMPLOYEE_WRITABLE_FIELDS) {
    const val = (form as any)[key]
    if (val !== undefined) payload[key] = val
  }
  return payload
}

function showEditDialog(row: any) {
  isEdit.value = true
  Object.assign(form, {
    id: row.id,
    emp_no: row.emp_no,
    name: row.name,
    team: row.team ?? '',
    skill_level: row.skill_level ?? '初级',
    phone: row.phone ?? '',
    status: row.status ?? 'active'
  })
  dialogVisible.value = true
}

async function handleSubmit() {
  await formRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submitLoading.value = true
    try {
      const apiMethod = isEdit.value ? api.put : api.post
      const url = isEdit.value ? `/employees/${form.id}` : '/employees'
      const payload = buildEmployeePayload()
      const response = await apiMethod(url, payload)
      if (response.data.code === 200) {
        ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
        dialogVisible.value = false
        fetchEmployees()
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
  await ElMessageBox.confirm('确定要删除该员工吗？', '确认', { type: 'warning' })
  try {
    const response = await api.delete(`/employees/${row.id}`)
    if (response.data.code === 200) {
      ElMessage.success('删除成功')
      fetchEmployees()
    } else {
      ElMessage.error(response.data.message)
    }
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

function getSkillTagType(skill: string) {
  const map: Record<string, string> = {
    '初级': 'info',
    '中级': 'warning',
    '高级': 'success'
  }
  return map[skill] || 'info'
}

onMounted(fetchEmployees)
</script>
