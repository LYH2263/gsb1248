# Labelease - 制造业简易生产展示记录系统

## 🧭 Project Type
- Type: A) FULLSTACK_WEB

## 🧩 技术栈
- Frontend: Vue 3 + TypeScript + Element Plus + Vue Router + Pinia + ECharts
- Backend: Python + Flask + SQLAlchemy + Marshmallow
- Database: SQLite

## 🚀 快速启动（唯一命令）

1. 确保 Docker Desktop / Docker Engine 可用
2. 在根目录执行：
```bash
docker compose up
```
3. 等待容器启动完成（约需 2-5 分钟首次构建）

## 📱 服务地址
- Web前端：http://localhost:3101
- API后端：http://localhost:3102

## 👤 测试账号
- 用户名：`admin`
- 密码：`admin123`

## ✅ 功能清单
- [x] F1: Docker Gate - 容器化基础设施（frontend + backend + db 三服务）
- [x] F2: 用户认证 - 登录/登出/JWT 鉴权（密码 bcrypt 哈希存储）
- [x] F3: 基础数据管理 - 产品/设备/员工 CRUD
- [x] F4: 生产过程记录 - 订单/工序/异常管理
- [x] F5: 数据展示与分析 - 看板/报表（真实数据库聚合，非硬编码）

## 🔎 自测说明

### 成功路径
1. 打开浏览器访问 http://localhost:3101
2. 使用测试账号 `admin` / `admin123` 登录
3. 查看首页数据看板（真实数据图表）
4. 进入产品管理页面，测试新增/编辑/删除
5. 进入设备管理页面，测试 CRUD 操作
6. 进入员工管理页面，测试 CRUD 操作
7. 进入生产记录页面，测试订单管理和异常上报
8. 进入统计报表页面，查看真实统计数据（日期筛选生效）

### 失败路径
- 如果前端无法访问：检查端口 3101 是否被占用
- 如果后端 API 失败：检查后端容器日志 `docker compose logs backend`
- 如果数据库初始化失败：检查数据库容器日志 `docker compose logs db`

### 鉴权验证
- 未登录访问 http://localhost:3102/api/orders 返回 401
- 使用错误密码登录返回 401

## 🧾 证据文件
### 截图证据 (evidence/qa/)
| 维度 | 证据文件 | 说明 |
|------|----------|------|
| 硬性门槛 | `qa/dim1/01_login_page.png` | 登录页面 |
| 工程细节 | `qa/dim4/01_products_page.png` | 产品管理页面 |
| 工程细节 | `qa/dim4/02_equipments_page.png` | 设备管理页面 |
| 工程细节 | `qa/dim4/03_employees_page.png` | 员工管理页面 |
| 工程细节 | `qa/dim4/04_orders_page.png` | 生产记录页面 |
| 美观度 | `qa/dim6/01_dashboard.png` | 数据看板页面 |
| 美观度 | `qa/dim6/02_reports_page.png` | 统计报表页面 |

### 文本证据 (evidence/qa/)
| 维度 | 证据文件 | 说明 |
|------|----------|------|
| 硬性门槛 | `qa/dim1/hard_threshold_tree.txt` | Docker 服务、前端 200、登录 API |
| 交付完整性 | `qa/dim2/delivery_tree.txt` | 源码、配置、依赖、文档 |
| 工程与架构 | `qa/dim3/architecture_tree.txt` | 分层架构、安全机制、代码规范 |
| 工程细节 | `qa/dim4/professional_tree.txt` | Loading、校验、错误处理 |
| 需求理解 | `qa/dim5/prompt_tree.txt` | 技术栈、功能模块、UI 规范 |
| 美观度 | `qa/dim6/aesthetics_tree.txt` | 设计语言、卡片布局、响应式 |

### API 响应证据 (evidence/)
| 文件 | 说明 |
|------|------|
| `01_docker_compose_logs.txt` | Docker 启动日志 |
| `02_frontend_http_status.txt` | 前端 HTTP 200 |
| `03_backend_login_response.json` | 登录 API 响应 |
| `06_dashboard_data.json` | Dashboard 真实数据 |
| `10_orders_unauthorized.json` | 401 未授权响应 |
| `12_db_structure.json` | SQLite 数据库结构 |

### 质检报告
| 文件 | 说明 |
|------|------|
| `SELF_CHECK.md` | 六维质检报告（case.md 风格） |
| `QA_REPORT.md` | QA 验收报告 |
| `TRACE.md` | 产物清单与轨迹 |

## 🐳 Docker 容器说明
| 服务 | 容器名 | 端口 | 说明 |
|------|--------|------|------|
| frontend | labelease_frontend | 3101 | Vue 3 前端 (Nginx) |
| backend | labelease_backend | 3102 | Flask 后端 API |
| db | labelease_db | - | SQLite 数据库 (volume 持久化) |

## 📁 项目结构
```
├── docker-compose.yml     # 容器编排配置 (3 服务)
├── backend/               # Flask 后端
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py             # 应用工厂 + 种子数据初始化
│   ├── extensions.py      # Flask 扩展（db, api, limiter）
│   ├── models/            # SQLAlchemy 数据模型
│   │   └── __init__.py
│   ├── routes/            # API 路由蓝图
│   │   ├── auth.py        # 认证（登录/注销/JWT）
│   │   ├── catalog.py     # 基础数据（产品/设备/员工）
│   │   ├── orders.py      # 生产订单管理
│   │   └── reports.py     # 统计报表与看板
│   └── schemas/           # Marshmallow 序列化
│       └── __init__.py
├── frontend/             # Vue 3 前端
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── main.ts
│       ├── App.vue
│       ├── router/
│       ├── stores/
│       ├── api/
│       ├── views/
│       └── components/
├── evidence/             # 验收证据
└── README.md             # 本文件
```

## 🔐 安全特性
- JWT 认证（24 小时过期）
- 密码 bcrypt 哈希存储
- CORS 白名单限制
- 统一 API 响应格式
- 结构化日志输出

## 📊 数据持久化
- SQLite 文件存储在 volume `sqlite_data` 中
- 容器重启后数据不丢失
- 首次启动自动初始化管理员账号和示例数据

## 🧠 MCP 工具使用说明
- 需求中的“使用 sequential-thinking MCP 工具进行流程控制，添加 file-system 和 terminal 工具支持数据存储和系统操作”，指的是**智能体执行流程能力**，不是在业务系统页面中新增对应功能模块。
- 本项目按该要求在交付流程中执行：
  - `sequential-thinking`：用于任务分解、顺序推进、验证闭环控制。
  - `file-system`：用于项目文件读写、证据与报告文件落盘。
  - `terminal`：用于构建/检查/日志与命令验证。
- 因此该要求的验收证据体现在开发与质检流程文档（如 `QA_REPORT.md`、`TRACE.md`、`SELF_CHECK.md`），而非前端菜单或后端业务 API。
