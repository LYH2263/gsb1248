import api from './index'

// ---- 点检计划 ----

export function getInspectionPlans(params?: Record<string, any>) {
  return api.get('/inspection/plans', { params })
}

export function createInspectionPlan(data: Record<string, any>) {
  return api.post('/inspection/plans', data)
}

export function updateInspectionPlan(id: number, data: Record<string, any>) {
  return api.put(`/inspection/plans/${id}`, data)
}

// ---- 点检记录（登记点检结果） ----

export function getInspectionRecords(params?: Record<string, any>) {
  return api.get('/inspection/records', { params })
}

export function createInspectionRecord(data: Record<string, any>) {
  return api.post('/inspection/records', data)
}

// ---- 保养工单 ----

export function getMaintenanceOrders() {
  return api.get('/maintenance/orders')
}

export function createMaintenanceOrder(data: Record<string, any>) {
  return api.post('/maintenance/orders', data)
}

export function updateMaintenanceOrder(id: number, data: Record<string, any>) {
  return api.put(`/maintenance/orders/${id}`, data)
}

// ---- 点检看板统计（逾期未点检等） ----

export function getInspectionStats() {
  return api.get('/inspection/stats')
}
