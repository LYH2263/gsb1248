import api from './index'

export function getInspectionPlans() {
  return api.get('/inspection/plans')
}

export function createInspectionPlan(data: { equipment_id: number; cycle_days: number; last_inspection_at?: string }) {
  return api.post('/inspection/plans', data)
}

export function updateInspectionPlan(id: number, data: Record<string, any>) {
  return api.put(`/inspection/plans/${id}`, data)
}

export function deleteInspectionPlan(id: number) {
  return api.delete(`/inspection/plans/${id}`)
}

export function submitInspectionRecord(planId: number, data: { result: string; remark?: string; inspector?: string }) {
  return api.post(`/inspection/plans/${planId}/record`, data)
}

export function getInspectionRecords(equipmentId?: number) {
  const params: Record<string, any> = {}
  if (equipmentId) params.equipment_id = equipmentId
  return api.get('/inspection/records', { params })
}

export function generateMaintenanceOrder(recordId: number) {
  return api.post(`/inspection/records/${recordId}/generate-maintenance`)
}

export function getMaintenanceOrders() {
  return api.get('/maintenance/orders')
}

export function createMaintenanceOrder(data: { equipment_id: number; description?: string; assignee?: string }) {
  return api.post('/maintenance/orders', data)
}

export function updateMaintenanceOrder(id: number, data: Record<string, any>) {
  return api.put(`/maintenance/orders/${id}`, data)
}

export function getOverdueCount() {
  return api.get('/inspection/overdue-count')
}
