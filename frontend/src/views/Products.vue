<template>
  <div class="products-page">
    <div class="page-header">
      <h2>产品管理 Product Management</h2>
    </div>

    <div class="card">
      <div class="toolbar">
        <div class="filter-section">
          <el-input 
            v-model="searchKeyword" 
            placeholder="搜索产品名称或编码" 
            style="width: 260px" 
            :prefix-icon="Search" 
            clearable 
            @clear="fetchProducts" 
            @keyup.enter="fetchProducts" 
          />
          <el-button type="primary" :icon="Search" @click="fetchProducts">搜索</el-button>
        </div>
        <el-button type="primary" :icon="Plus" @click="showAddDialog">新增产品</el-button>
      </div>

      <el-table :data="products" v-loading="loading" stripe style="width: 100%" class="data-table">
        <el-table-column prop="code" label="产品编码" width="150" />
        <el-table-column prop="name" label="产品名称" min-width="150" />
        <el-table-column prop="spec" label="规格" width="150" />
        <el-table-column prop="unit" label="单位" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'" effect="plain">
              {{ row.status === 'active' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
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

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑产品' : '新增产品'" width="600px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" class="dialog-form">
        <el-form-item label="产品编码" prop="code">
          <el-input v-model="form.code" :disabled="isEdit" placeholder="请输入唯一编码" />
        </el-form-item>
        <el-form-item label="产品名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入产品名称" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格" prop="spec">
              <el-input v-model="form.spec" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位" prop="unit">
              <el-input v-model="form.unit" placeholder="个" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="状态" prop="status">
          <el-radio-group v-model="form.status">
            <el-radio value="active">启用</el-radio>
            <el-radio value="inactive">禁用</el-radio>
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

const products = ref<any[]>([])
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
  spec: '',
  unit: '个',
  status: 'active'
})

const rules = {
  code: [{ required: true, message: '请输入产品编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入产品名称', trigger: 'blur' }]
}

async function fetchProducts() {
  loading.value = true
  try {
    const params: Record<string, string> = {}
    if (searchKeyword.value.trim()) {
      params.keyword = searchKeyword.value.trim()
    }
    const response = await api.get('/products', { params })
    if (response.data.code === 200) {
      products.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取产品列表失败')
  } finally {
    loading.value = false
  }
}

function showAddDialog() {
  isEdit.value = false
  Object.assign(form, { id: 0, code: '', name: '', spec: '', unit: '个', status: 'active' })
  dialogVisible.value = true
}

// Writable fields the backend accepts for products
const PRODUCT_WRITABLE_FIELDS = ['code', 'name', 'spec', 'unit', 'status']

function buildProductPayload() {
  const payload: Record<string, any> = {}
  for (const key of PRODUCT_WRITABLE_FIELDS) {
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
    spec: row.spec ?? '',
    unit: row.unit ?? '个',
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
      const url = isEdit.value ? `/products/${form.id}` : '/products'
      const payload = buildProductPayload()
      const response = await apiMethod(url, payload)
      if (response.data.code === 200) {
        ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
        dialogVisible.value = false
        fetchProducts()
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
  await ElMessageBox.confirm('确定要删除该产品吗？', '确认', { type: 'warning' })
  try {
    const response = await api.delete(`/products/${row.id}`)
    if (response.data.code === 200) {
      ElMessage.success('删除成功')
      fetchProducts()
    } else {
      ElMessage.error(response.data.message)
    }
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

function formatDate(dateStr: string) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

onMounted(fetchProducts)
</script>
