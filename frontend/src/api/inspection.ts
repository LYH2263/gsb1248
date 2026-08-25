import api from './index'

export interface InspectionPlan {
  id: number
  equipment_id: number
  cycle_days: number
  last_inspected_at: string | null
  next_due_at: string | null
  is_overdue: boolean
  created_at: string
  equipment?: { id: number; code: string; name: string; status: string; line?: string }
}

export interface InspectionRecord {
  id: number
  plan_id: number
  equipment_id: number
  result: 'normal' | 'abnormal'
  remark?: string
  inspected_by?: string
  inspected_at: string
  created_at: string
  equipment?: { id: number; code: string; name: string; status: string }
}

export interface MaintenanceOrder {
  id: number
  order_no: string
  equipment_id: number
  inspection_record_id?: number | null
  description?: string
  status: 'pending' | 'completed'
  created_at: string
  completed_at?: string | null
  equipment?: { id: number; code: string; name: string; status: string }
}

// 点检计划
export function getInspectionPlans(params?: { equipment_id?: number }) {
  return api.get('/inspection/plans', { params })
}

export function createInspectionPlan(data: { equipment_id: number; cycle_days: number }) {
  return api.post('/inspection/plans', data)
}

// 点检记录
export function getInspectionRecords(params?: { equipment_id?: number }) {
  return api.get('/inspection/records', { params })
}

export function createInspectionRecord(data: { plan_id: number; result: 'normal' | 'abnormal'; remark?: string }) {
  return api.post('/inspection/records', data)
}

// 保养工单
export function getMaintenanceOrders(params?: { equipment_id?: number }) {
  return api.get('/inspection/maintenance-orders', { params })
}

export function createMaintenanceOrder(data: { equipment_id: number; inspection_record_id?: number; description?: string }) {
  return api.post('/inspection/maintenance-orders', data)
}

export function completeMaintenanceOrder(id: number) {
  return api.put(`/inspection/maintenance-orders/${id}`, { status: 'completed' })
}
