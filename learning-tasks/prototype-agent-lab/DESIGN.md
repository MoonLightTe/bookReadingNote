---
version: "1.0"
name: "EIS5 急诊急救平台 PC 端原型设计契约"
sources:
  - "正式研发仓（视觉 Token 真值源）：eis5-platform/frontend/packages/style/src/themes/default.css + docs/ui-ux-spec.md"
  - "产品原型仓（布局与医疗安全基线）：eis5-product-prototype/EIS5-PC/docs/design-system.md"
---

## 1. Design Principles & Medical Priority（医疗工作站第一原则）

- **医疗安全与患者识别优先**：风险（危急值、过敏、禁忌、隔离）和破坏性操作**必须有明确文字标签**，严禁只靠颜色区分；跨患者操作前必须再次展示患者身份。
- **信息密度优先、零视觉抖动**：桌面高频扫描工作台，减少装饰性留白，关键操作和患者身份固定位置，不随意跳动。
- **隐私默认保护 & 操作可追溯**：电话、证件号默认脱敏；关键临床操作展示操作人、时间、状态与原因。
- **医疗信息展示优先级（由高到低）**：
  1. 患者身份与当前就诊对象（姓名、性别、年龄、床号/就诊号）
  2. 危急值、过敏、禁忌、隔离等高风险标识（**不得折叠、截断或仅藏在 Tooltip**）
  3. 当前任务、执行状态与主操作
  4. 医嘱、诊断、检验检查等临床信息
  5. 来源、操作人、更新时间等追溯信息

## 2. Color Palette（以正式研发仓 default.css 为真值源）

```yaml
colors:
  # 品牌主色（两仓一致）
  primary:        { value: "#3d707f", role: "主操作按钮、链接、当前焦点、选中态反白背景" }
  primary-hover:  { value: "#2c5560", role: "主操作 hover 态" }
  primary-soft:   { value: "#ecf1f2", role: "表格行 hover 背景、极浅提示区（禁止作选中态背景）" }

  # 表面与边框
  bg-page:        { value: "#f7f8f9", role: "页面工作区画布背景、表头背景" }
  bg-card:        { value: "#ffffff", role: "内容模块、卡片、弹窗、侧边栏、选中态反白文字" }
  bg-cover:       { value: "#477582", role: "仅门户顶部栏 / 封面 / 登录页大背景" }
  border-base:    { value: "#dddddd", role: "输入框/卡片 1px 边框、分割线、表格行线" }

  # 文字色（医疗深青黑，禁用纯黑 #000）
  text-primary:   { value: "#1f2a30", role: "标题、正文、表头、表单值" }
  text-secondary: { value: "#5b6a72", role: "次要说明、时间戳、空态文案" }
  text-tertiary:  { value: "#8b989f", role: "弱辅助信息" }
  text-disabled:  { value: "#bbc5ca", role: "placeholder、禁用态文字" }

  # 功能状态色（仅表达语义，禁作装饰）
  success:        { value: "#2ea257", role: "完成、正常、启用、归档" }
  warning:        { value: "#ed6a0c", role: "待复核、临界提醒、警示操作" }
  danger:         { value: "#d40000", role: "危急值、删除、作废、必填校验红框" }

  # 急诊分诊级别专用色（Ⅰ–Ⅴ 级，仅用于分诊标签）
  triage-1:       { value: "#d40000", role: "Ⅰ级（红区·濒危）" }
  triage-2:       { value: "#ed6a0c", role: "Ⅱ级（红区·危重）" }
  triage-3:       { value: "#e6af2d", role: "Ⅲ级（黄区·急症）" }
  triage-4:       { value: "#2ea257", role: "Ⅳ级（绿区·非急症）" }
  triage-5:       { value: "#3d707f", role: "Ⅴ级（绿区·非急症）" }
```

## 3. Typography（字号行高锁定 + 3 档字重）

- **字体栈**：`'Alibaba PuHuiTi 2.0', 'Source Han Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif`。
- **数字与编码**：时间戳、床号、体征数值、金额、编号必须开启 `font-variant-numeric: tabular-nums`。

```yaml
typography:
  sizes: # 字号 / 绑定行高
    xs:    "10px / 16px" # 极紧凑标签、徽标
    sm:    "12px / 18px" # 表头、表格单元格、状态标签、时间戳
    base:  "14px / 20px" # 正文、按钮、表单输入（主字号）
    md:    "16px / 24px" # 弹窗标题、模块标题
    lg:    "18px / 26px" # 患者 Banner 姓名、页面标题
    xl:    "20px / 28px" # 核心统计数据、一级标题
  weights: [400, 500, 600] # 400 正文/单元格；500 表头/按钮/label/选中项；600 页面大标题/危急数值
```

## 4. Layout, Spacing & Shape（4px 序列 + 紧凑高度）

```yaml
spacing:
  tight:    "4px"  # 图标与文字、标签内边距
  default:  "8px"  # 模块间距、按钮间距、label 与控件间距、高密度工作区常规内边距
  list-x:   "12px" # 列表行水平留白
  section:  "16px" # 配置页四周页面边距、查询区 padding、栅格 gap、表单行距
  modal-x:  "20px" # 弹窗内容左右内边距
  confirm:  "24px" # 两列表单列间距、高危二次确认弹窗内容区留白

layout:
  header-height:  "40px"  # 工作站顶部栏（门户/配置壳可用 48px）
  sidebar-width:  "200px" # 可折叠左侧栏
  control-height: "30px"  # 按钮、输入框、下拉框、日期选择器（紧凑表行内操作 24px）
  list-row:       "30px"  # 紧凑列表/表格行高（常规表格 32px）
  modal-widths:   { small: "480px", medium: "640px", large: "1000px", search: "85vw" }

radius:  { control: "4px", card-sm: "4px", dialog: "8px", pill: "9999px" }
shadows:
  s1: "0 1px 2px rgba(31,42,48,0.06)"   # 激活输入、小卡片
  s2: "0 4px 12px rgba(31,42,48,0.08)"  # 下拉、Popover、Tooltip
  s3: "0 8px 24px rgba(31,42,48,0.12)"  # 模态弹窗、抽屉
```

- **工作站标准信息流顺序**：`顶部栏 → 患者/业务上下文 Banner → 二级 Tabs → 白色查询/工具栏 → 表格/主内容区 → 分页或底部固定操作区`。
- **响应式底线**：≥1366px 12 列 / 1024–1365px 8 列 / <1024px 先折行查询条件再收起侧栏；**绝不压缩患者身份、风险标签、主操作和表格操作列**。

## 5. Signature Interaction Patterns（EIS5 核心交互规范）

- **选中态反白**：菜单、Tab、列表行、树节点、Tag 选中统一 `背景 #3d707f + 文字 #ffffff + 字重 500`；hover 时仅降低 10% 亮度（仅复合图文卡片豁免，改用 `2px solid #3d707f` 描边）。
- **分割线两端贴边**：标题栏、工具栏、弹窗 header/footer 分割线必须**横跨容器全宽贴边**，不得随容器 padding 缩进。
- **查询区规范**：白底 + 1px 最浅边框，不给筛选项或整行查询区加灰色底色填充；Label 右对齐（72–100px），按钮组靠最后一行右侧。
- **按钮层级**：同组操作区最多 **1 个** `primary`（青绿实心），其余用白底灰框 `default` 或 `plain`；操作从“次要 → 主要”排布，主操作在最右侧；高危删除/作废用红色文字/按钮 + 二次确认。
- **表单双态校验**：`label-position: right`；**必填错误**用 `1px #d40000` 红框 + `#f8e8ea` 浅红底（不显示下方文字）；**格式错误**显示内联红字提示。
- **表格与状态边界**：操作列固定右侧（120–180px，使用 12px 链接按钮）；时间/状态短字段不换行；所有列表/面板必须完整设计 `loading / empty / error / 筛选无结果` 四态。

## 6. Anti-Patterns（禁用黑名单）

- ❌ 禁止紫蓝渐变、毛玻璃、霓虹光效、纯黑文字（`#000`）或纯黑重阴影。
- ❌ 禁止斜体（医疗场景严禁斜体强调，统一用字重 `600` 或主色）。
- ❌ 禁止选中态使用“浅主色底 + 主色字”（旧样式，已废弃）。
- ❌ 禁止给查询区/筛选条铺灰色大背景块。
- ❌ 禁止非序列圆角（`3px / 5px / 6px / 12px`）或非 4px 倍数间距。
- ❌ 禁止 `Lorem ipsum` 或假英文，Mock 数据必须使用真实临床急诊数据（姓名、脱敏手机号、床号、分诊 Ⅰ–Ⅴ 级、危急值、时间戳）。
