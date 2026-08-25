import api from './index'

// 点检计划
export interface InspectionPlan {
  id: number
  equipment_id: number
  cycle_days: number
  last_inspected_at: string | null
  next_due_at: string | null
  status: string
  equipment?: any
}

// 点检记录
export interface InspectionRecord {
  id: number
  plan_id: number | null
  equipment_id: number
  result: string
  remark?: string
  inspected_by?: string
  inspected_at: string
  equipment?: any
}

// 保养工单
export interface MaintenanceOrder {
  id: number
  order_no: string
  equipment_id: number
  inspection_record_id: number | null
  description?: string
  status: string
  created_at: string
  completed_at: string | null
  equipment?: any
}

// 获取点检计划（可按设备过滤）
export function fetchInspectionPlans(equipmentId?: number) {
  const params: Record<string, any> = {}
  if (equipmentId) params.equipment_id = equipmentId
  return api.get('/inspection/plans', { params })
}

// 新建点检计划
export function createInspectionPlan(payload: Partial<InspectionPlan>) {
  return api.post('/inspection/plans', payload)
}

// 获取点检记录（可按设备过滤）
export function fetchInspectionRecords(equipmentId?: number) {
  const params: Record<string, any> = {}
  if (equipmentId) params.equipment_id = equipmentId
  return api.get('/inspection/records', { params })
}

// 登记本次点检结果（normal / abnormal）
export function createInspectionRecord(payload: Partial<InspectionRecord>) {
  return api.post('/inspection/records', payload)
}

// 获取保养工单
export function fetchMaintenanceOrders() {
  return api.get('/inspection/maintenance-orders')
}

// 据点检结果生成保养工单
export function createMaintenanceOrder(payload: Partial<MaintenanceOrder>) {
  return api.post('/inspection/maintenance-orders', payload)
}

// 更新保养工单状态（completed → 设备恢复正常）
export function updateMaintenanceOrder(id: number, status: string) {
  return api.put(`/inspection/maintenance-orders/${id}`, { status })
}
