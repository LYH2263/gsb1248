from marshmallow import Schema, fields as ma_fields

class UserLoginSchema(Schema):
    username = ma_fields.Str(required=True)
    password = ma_fields.Str(required=True)

class UserSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    username = ma_fields.Str()
    role = ma_fields.Str()
    created_at = ma_fields.DateTime(dump_only=True)

class ProductSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    code = ma_fields.Str(required=True)
    name = ma_fields.Str(required=True)
    spec = ma_fields.Str(allow_none=True)
    unit = ma_fields.Str(allow_none=True)
    status = ma_fields.Str(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)

class EquipmentSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    code = ma_fields.Str(required=True)
    name = ma_fields.Str(required=True)
    model = ma_fields.Str(allow_none=True)
    line = ma_fields.Str(allow_none=True)
    status = ma_fields.Str(allow_none=True)
    last_maintained_at = ma_fields.DateTime(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)

class EmployeeSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    emp_no = ma_fields.Str(required=True)
    name = ma_fields.Str(required=True)
    team = ma_fields.Str(allow_none=True)
    skill_level = ma_fields.Str(allow_none=True)
    phone = ma_fields.Str(allow_none=True)
    status = ma_fields.Str(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)

class ProductionOrderSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    order_no = ma_fields.Str(required=True)
    product_id = ma_fields.Integer(allow_none=True)
    planned_qty = ma_fields.Integer(allow_none=True)
    completed_qty = ma_fields.Integer(allow_none=True)
    status = ma_fields.Str(allow_none=True)
    start_time = ma_fields.DateTime(allow_none=True)
    due_time = ma_fields.DateTime(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)
    product = ma_fields.Nested(ProductSchema, dump_only=True)

class ProcessRecordSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    order_id = ma_fields.Integer(allow_none=True)
    process_name = ma_fields.Str(required=True)
    equipment_id = ma_fields.Integer(allow_none=True)
    employee_id = ma_fields.Integer(allow_none=True)
    planned_qty = ma_fields.Integer(allow_none=True)
    good_qty = ma_fields.Integer(allow_none=True)
    defect_qty = ma_fields.Integer(allow_none=True)
    process_time = ma_fields.DateTime(allow_none=True)
    remark = ma_fields.Str(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)
    equipment = ma_fields.Nested(EquipmentSchema, dump_only=True)
    employee = ma_fields.Nested(EmployeeSchema, dump_only=True)

class ExceptionSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    order_id = ma_fields.Integer(allow_none=True)
    process_record_id = ma_fields.Integer(allow_none=True)
    type = ma_fields.Str(required=True)
    severity = ma_fields.Str(allow_none=True)
    description = ma_fields.Str(required=True)
    status = ma_fields.Str(allow_none=True)
    reported_by = ma_fields.Str(allow_none=True)
    occurred_at = ma_fields.DateTime(allow_none=True)
    resolved_at = ma_fields.DateTime(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)

class InspectionPlanSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    equipment_id = ma_fields.Integer(required=True)
    cycle_days = ma_fields.Integer(allow_none=True)
    last_inspected_at = ma_fields.DateTime(allow_none=True)
    next_due_at = ma_fields.DateTime(allow_none=True)
    status = ma_fields.Str(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)
    equipment = ma_fields.Nested(EquipmentSchema, dump_only=True)

class InspectionRecordSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    plan_id = ma_fields.Integer(allow_none=True)
    equipment_id = ma_fields.Integer(required=True)
    result = ma_fields.Str(required=True)
    remark = ma_fields.Str(allow_none=True)
    inspected_by = ma_fields.Str(allow_none=True)
    inspected_at = ma_fields.DateTime(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)
    equipment = ma_fields.Nested(EquipmentSchema, dump_only=True)

class MaintenanceOrderSchema(Schema):
    id = ma_fields.Integer(dump_only=True)
    order_no = ma_fields.Str(allow_none=True)
    equipment_id = ma_fields.Integer(required=True)
    inspection_record_id = ma_fields.Integer(allow_none=True)
    description = ma_fields.Str(allow_none=True)
    status = ma_fields.Str(allow_none=True)
    created_at = ma_fields.DateTime(dump_only=True)
    completed_at = ma_fields.DateTime(allow_none=True)
    equipment = ma_fields.Nested(EquipmentSchema, dump_only=True)

user_login_schema = UserLoginSchema()
user_schema = UserSchema()
product_schema = ProductSchema()
equipment_schema = EquipmentSchema()
employee_schema = EmployeeSchema()
order_schema = ProductionOrderSchema()
process_record_schema = ProcessRecordSchema()
exception_schema = ExceptionSchema()
inspection_plan_schema = InspectionPlanSchema()
inspection_record_schema = InspectionRecordSchema()
maintenance_order_schema = MaintenanceOrderSchema()
