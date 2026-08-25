<template>
  <div class="dashboard">
    <div class="page-header">
      <h2>数据看板</h2>
      <div class="header-actions">
        <el-button type="primary" :icon="Refresh" circle @click="refreshData" />
      </div>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon-wrapper primary-bg">
          <el-icon><Tickets /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ overview.total_orders || 0 }}</div>
          <div class="stat-label">总订单数 Total Orders</div>
        </div>
      </div>
      <div class="stat-card green">
        <div class="stat-icon-wrapper success-bg">
          <el-icon><CircleCheck /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ overview.completed_orders || 0 }}</div>
          <div class="stat-label">已完成 Completed</div>
        </div>
      </div>
      <div class="stat-card orange">
        <div class="stat-icon-wrapper warning-bg">
          <el-icon><Timer /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ overview.pending_orders || 0 }}</div>
          <div class="stat-label">待处理 Pending</div>
        </div>
      </div>
      <div class="stat-card blue">
        <div class="stat-icon-wrapper danger-bg">
          <el-icon><Warning /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ overview.pending_exceptions || 0 }}</div>
          <div class="stat-label">待处理异常 Exceptions</div>
        </div>
      </div>
      <div class="stat-card red">
        <div class="stat-icon-wrapper danger-bg">
          <el-icon><AlarmClock /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ inspectionStats.overdue_count || 0 }}</div>
          <div class="stat-label">逾期未点检 Overdue</div>
        </div>
      </div>
    </div>

    <div class="chart-container">
      <div class="chart-header">
        <div class="chart-title">产量趋势 (近7天) Production Trend</div>
      </div>
      <div ref="trendChartRef" style="height: 350px;"></div>
    </div>

    <div class="charts-row">
      <div class="chart-container half">
        <div class="chart-title">订单状态分布 Order Status</div>
        <div ref="orderChartRef" style="height: 300px;"></div>
      </div>
      <div class="chart-container half">
        <div class="chart-title">异常类型分布 Exception Types</div>
        <div ref="exceptionChartRef" style="height: 300px;"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import api from '../api'
import { getInspectionStats } from '../api/inspection'
import { Tickets, CircleCheck, Timer, Warning, AlarmClock, Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const overview = ref<any>({})
const inspectionStats = ref<any>({})
const trendChartRef = ref<HTMLElement>()
const orderChartRef = ref<HTMLElement>()
const exceptionChartRef = ref<HTMLElement>()

let trendChart: echarts.ECharts | null = null
let orderChart: echarts.ECharts | null = null
let exceptionChart: echarts.ECharts | null = null

// Brand Colors
const colors = {
  primary: '#165DFF',
  success: '#00B42A',
  warning: '#FF7D00',
  danger: '#F53F3F',
  info: '#86909C'
}

async function fetchOverview() {
  try {
    const response = await api.get('/dashboard/overview')
    if (response.data.code === 200) {
      overview.value = response.data.data
      updateOrderChart()
    }
  } catch (error) {
    console.error('获取看板数据失败', error)
  }
}

async function fetchInspectionStats() {
  try {
    const response = await getInspectionStats()
    if (response.data.code === 200) {
      inspectionStats.value = response.data.data
    }
  } catch (error) {
    console.error('获取点检统计失败', error)
  }
}

async function fetchTrendData() {
  try {
    const response = await api.get('/dashboard/trend')
    if (response.data.code === 200 && trendChartRef.value) {
      const data = response.data.data
      trendChart?.setOption({
        xAxis: { 
          data: data.dates,
          axisLine: { lineStyle: { color: '#E5E6EB' } },
          axisLabel: { color: '#4E5969' }
        },
        yAxis: {
          splitLine: { lineStyle: { type: 'dashed', color: '#E5E6EB' } }
        },
        series: [
          { 
            name: '产量', 
            data: data.production,
            itemStyle: { color: colors.primary },
            areaStyle: {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: 'rgba(22, 93, 255, 0.3)' },
                { offset: 1, color: 'rgba(22, 93, 255, 0)' }
              ])
            }
          },
          { 
            name: '次品', 
            data: data.defects,
            itemStyle: { color: colors.danger }
          }
        ]
      })
    }
  } catch (error) {
    console.error('获取趋势数据失败', error)
  }
}

async function fetchExceptionData() {
  try {
    const response = await api.get('/dashboard/exceptions')
    if (response.data.code === 200 && exceptionChartRef.value) {
      const data = response.data.data
      exceptionChart?.setOption({
        series: [{ 
          data: data,
          itemStyle: {
            borderRadius: 5,
            borderColor: '#fff',
            borderWidth: 2
          }
        }]
      })
    }
  } catch (error) {
    console.error('获取异常数据失败', error)
  }
}

function initCharts() {
  if (trendChartRef.value) {
    trendChart = echarts.init(trendChartRef.value)
    trendChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '12%', containLabel: true },
      legend: { bottom: 0, icon: 'circle' },
      xAxis: { type: 'category', data: [] },
      yAxis: { type: 'value' },
      series: [
        { name: '产量', type: 'line', data: [], smooth: true, symbolSize: 8 },
        { name: '次品', type: 'line', data: [], smooth: true, symbolSize: 8 }
      ]
    })
  }

  if (orderChartRef.value) {
    orderChart = echarts.init(orderChartRef.value)
    updateOrderChart()
  }

  if (exceptionChartRef.value) {
    exceptionChart = echarts.init(exceptionChartRef.value)
    exceptionChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: '0', icon: 'circle' },
      color: [colors.danger, colors.warning, colors.info, colors.primary, colors.success],
      series: [{
        type: 'pie',
        radius: ['50%', '70%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: false,
        label: { show: false },
        emphasis: { label: { show: true, fontSize: '16', fontWeight: 'bold' } },
        itemStyle: {
            borderRadius: 10,
            borderColor: '#fff',
            borderWidth: 2
        },
        data: []
      }]
    })
  }
}

function updateOrderChart() {
  if (orderChartRef.value && orderChart) {
    orderChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: '0', icon: 'circle' },
      color: [colors.success, colors.primary, colors.warning],
      series: [{
        name: '订单状态',
        type: 'pie',
        radius: '70%',
        center: ['50%', '45%'],
        data: [
          { value: overview.value.completed_orders || 0, name: '已完成' },
          { value: overview.value.in_progress_orders || 0, name: '进行中' },
          { value: overview.value.pending_orders || 0, name: '待处理' }
        ],
         itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.1)'
        }
      }]
    })
  }
}

const refreshData = async () => {
    loading.value = true
    await Promise.all([fetchOverview(), fetchTrendData(), fetchExceptionData(), fetchInspectionStats()])
    loading.value = false
    ElMessage.success('数据已更新')
}
const loading = ref(false)

onMounted(async () => {
  initCharts()
  await refreshData()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose()
  orderChart?.dispose()
  exceptionChart?.dispose()
})

function handleResize() {
  trendChart?.resize()
  orderChart?.resize()
  exceptionChart?.resize()
}
</script>

<style scoped>
.header-actions {
    display: flex;
    align-items: center;
}

.stats-grid {
    grid-template-columns: repeat(5, 1fr);
}

@media (max-width: 1400px) {
    .stats-grid {
        grid-template-columns: repeat(3, 1fr);
    }
}

.stat-card.red::after,
.stat-card:nth-child(5)::after {
    background-color: var(--color-danger);
}

.stat-card {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: flex-start;
  gap: 16px;
  padding: 24px;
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
.danger-bg { background: #FFECE8; color: var(--color-danger); }

.stat-content {
  display: flex;
  flex-direction: column;
}

.charts-row {
  display: flex;
  gap: 24px;
}

.charts-row .chart-container.half {
  flex: 1;
  min-width: 0; 
}
</style>
