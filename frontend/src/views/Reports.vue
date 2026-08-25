<template>
  <div class="reports-page">
    <div class="page-header">
      <h2>统计报表 Statistical Reports</h2>
    </div>

    <div class="card toolbar" style="margin-bottom: 24px;">
      <div class="filter-section">
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          :prefix-icon="Calendar"
        />
        <el-button type="primary" :icon="Search" @click="fetchReports">查询</el-button>
      </div>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon-wrapper primary-bg">
          <el-icon><DataBoard /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ reportData.summary?.total_orders || 0 }}</div>
          <div class="stat-label">总订单数</div>
        </div>
      </div>
      <div class="stat-card">
         <div class="stat-icon-wrapper success-bg">
          <el-icon><Select /></el-icon>
        </div>
        <div class="stat-content">
           <div class="stat-value">{{ reportData.summary?.total_completed_qty || 0 }}</div>
           <div class="stat-label">完成数量</div>
        </div>
      </div>
      <div class="stat-card">
         <div class="stat-icon-wrapper warning-bg">
          <el-icon><Close /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ reportData.summary?.total_defect_qty || 0 }}</div>
          <div class="stat-label">次品数量</div>
        </div>
      </div>
      <div class="stat-card">
         <div class="stat-icon-wrapper info-bg">
          <el-icon><TrendCharts /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ reportData.summary?.completion_rate || 0 }}%</div>
          <div class="stat-label">完成率</div>
        </div>
      </div>
    </div>

    <div class="card" style="margin-bottom: 24px;">
      <h3 class="section-title">订单详情</h3>
      <el-table :data="reportData.details || []" stripe style="width: 100%" class="data-table">
        <el-table-column prop="order_no" label="订单编号" width="160" />
        <el-table-column prop="product" label="产品" />
        <el-table-column prop="planned_qty" label="计划数量" width="100" />
        <el-table-column prop="completed_qty" label="完成数量" width="100" />
        <el-table-column prop="defect_qty" label="次品数量" width="100" />
        <el-table-column prop="rate" label="完成率" width="120">
          <template #default="{ row }">
             <el-progress 
                :percentage="row.rate" 
                :status="row.rate >= 90 ? 'success' : row.rate >= 60 ? 'warning' : 'exception'"
             />
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="charts-row">
      <div class="card chart-container half">
        <h3 class="section-title">异常统计</h3>
        <el-table :data="exceptionData.details || []" stripe style="width: 100%" class="data-table">
          <el-table-column prop="type" label="异常类型" />
          <el-table-column prop="severity" label="严重程度" width="100">
            <template #default="{ row }">
              <el-tag :type="getSeverityType(row.severity)" size="small">
                {{ row.severity }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="count" label="数量" width="80" />
          <el-table-column prop="resolved" label="已解决" width="80" />
        </el-table>
      </div>
      <div class="card chart-container half">
        <h3 class="section-title">异常分布</h3>
        <div ref="exceptionChartRef" class="chart-content" style="height: 300px;"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { Search, Calendar, DataBoard, Select, Close, TrendCharts } from '@element-plus/icons-vue'
import api from '../api'

interface DateRange {
  0: string
  1: string
}

interface ProductionSummary {
  total_orders: number
  total_planned_qty: number
  total_completed_qty: number
  total_defect_qty: number
  completion_rate: number
}

interface OrderDetail {
  order_no: string
  product: string
  planned_qty: number
  completed_qty: number
  defect_qty: number
  rate: number
}

interface ExceptionDetail {
  type: string
  severity: string
  count: number
  resolved: number
}

interface ReportData {
  summary: ProductionSummary
  details: OrderDetail[]
}

interface ExceptionData {
  total: number
  pending: number
  resolved: number
  by_severity: Record<string, number>
  by_type: Record<string, number>
  details: ExceptionDetail[]
}

const dateRange = ref<DateRange | null>(null)
const reportData = reactive<ReportData>({ summary: { total_orders: 0, total_planned_qty: 0, total_completed_qty: 0, total_defect_qty: 0, completion_rate: 0 }, details: [] })
const exceptionData = reactive<ExceptionData>({ total: 0, pending: 0, resolved: 0, by_severity: {}, by_type: {}, details: [] })
const exceptionChartRef = ref<HTMLElement | null>(null)
let exceptionChart: echarts.ECharts | null = null

function buildQueryParams(): Record<string, string> {
  const params: Record<string, string> = {}
  if (dateRange.value) {
    params.start = dateRange.value[0]
    params.end = dateRange.value[1]
  }
  return params
}

async function fetchReports() {
  try {
    const params = buildQueryParams()
    const [prodRes, excRes] = await Promise.all([
      api.get('/reports/production', { params }),
      api.get('/reports/exceptions', { params })
    ])
    if (prodRes.data.code === 200) {
      Object.assign(reportData, prodRes.data.data)
    }
    if (excRes.data.code === 200) {
      Object.assign(exceptionData, excRes.data.data)
      initExceptionChart()
    }
  } catch (error) {
    console.error('获取报表数据失败', error)
  }
}

function initExceptionChart() {
  if (exceptionChartRef.value && exceptionData.by_type) {
    if (exceptionChart) exceptionChart.dispose()
    exceptionChart = echarts.init(exceptionChartRef.value)
    const data = Object.entries(exceptionData.by_type).map(([name, value]) => ({ name, value }))
    exceptionChart.setOption({
      color: ['#165DFF', '#00B42A', '#F7BA1E', '#F53F3F', '#86909C'],
      tooltip: { 
          trigger: 'item',
          backgroundColor: 'rgba(255, 255, 255, 0.9)',
          borderColor: '#eee',
          borderWidth: 1,
          textStyle: { color: '#333' }
      },
      legend: { bottom: '5%' },
      series: [{
        type: 'pie',
        radius: ['45%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 6,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: { show: false },
        emphasis: {
          label: {
            show: true,
            fontSize: 16,
            fontWeight: 'bold'
          }
        },
        labelLine: { show: false },
        data
      }]
    })
  }
}

function getSeverityType(severity: string): string {
  const map: Record<string, string> = {
    high: 'danger',
    medium: 'warning',
    low: 'info'
  }
  return map[severity] || 'info'
}

onMounted(fetchReports)

onUnmounted(() => {
  exceptionChart?.dispose()
})
</script>

<style scoped>
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
  margin-bottom: 24px;
}

.stat-card {
  background: #fff;
  border-radius: var(--border-radius-base);
  padding: 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: var(--box-shadow-sm);
  border: 1px solid var(--color-border-light);
  transition: all 0.3s;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--box-shadow-hover);
}

.stat-icon-wrapper {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}
.primary-bg { background: var(--color-primary-light); color: var(--color-primary); }
.success-bg { background: #E8FFEA; color: var(--color-success); }
.warning-bg { background: #FFF7E8; color: var(--color-warning); }
.info-bg { background: #F2F3F5; color: var(--color-text-secondary); }

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--color-text-title);
  line-height: 1.2;
}

.stat-label {
  color: var(--color-text-secondary);
  font-size: 14px;
  margin-top: 4px;
}

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
}

.chart-container {
    height: 100%;
    display: flex;
    flex-direction: column;
}

.section-title {
    margin-bottom: 20px;
    font-size: 16px;
    font-weight: 600;
    color: var(--color-text-primary);
    border-left: 3px solid var(--color-primary);
    padding-left: 12px;
}
</style>
