const icon = (name, className = "") =>
  `<svg class="icon ${className}" aria-hidden="true"><use href="#i-${name}"></use></svg>`;

const API_BASE = window.location.protocol === "file:" ? "http://127.0.0.1:4173" : "";
const backend = { online: false, knowledgeCount: 0, graph: null };
let knowledgeDebounceTimer = null;
let monitoringPollTimer = null;

const knowledgeEntries = [
  {
    id: "KB-00184",
    title: "主机滑油压力持续偏低",
    equipment: "主机系统",
    category: "动力系统",
    version: "v3.2",
    updated: "2026-11-29",
    source: "技术手册 + 实际案例",
    summary:
      "船舶在稳定航行工况下，主机主滑油进口压力低于 0.22 MPa，并伴随滑油温度缓慢上升。故障通常由滑油泵磨损、吸入口堵塞、安全阀泄漏或轴瓦间隙异常引起。",
    causes: [
      { label: "滑油泵容积效率下降", percent: 46 },
      { label: "吸油滤器或管路堵塞", percent: 32 },
      { label: "调压阀异常或轴瓦间隙增大", percent: 22 },
    ],
    symptoms: ["压力低于 0.22 MPa", "滑油温度持续升高", "主机负荷未明显变化"],
    actions: [
      "先降低主机负荷，保持转速稳定，并确认滑油压力是否恢复。",
      "切换至备用滑油泵，检查主泵驱动端与泵体是否存在异常噪声。",
      "对比主滑油滤器前后压差，压差高于 0.08 MPa 时切换备用滤器。",
      "检查调压阀回油温度及开度，排除安全阀卡滞或弹簧失效。",
    ],
    tags: ["滑油压力", "主机", "润滑系统", "高压油泵"],
    relation: ["主机系统", "滑油泵", "主滑油滤器", "调压阀"],
  },
  {
    id: "KB-00217",
    title: "主机排气温度异常升高",
    equipment: "主机系统",
    category: "动力系统",
    version: "v2.8",
    updated: "2026-11-27",
    source: "技术通函 + 传感器数据",
    summary:
      "单缸排气温度高于同工况其他缸 35°C 以上时，应优先检查喷油定时、喷油器雾化状态、排气阀密封与涡轮增压器效率。",
    causes: [
      { label: "喷油器雾化不良或滴漏", percent: 41 },
      { label: "排气阀烧蚀、密封失效", percent: 34 },
      { label: "增压器效率下降或空冷器堵塞", percent: 25 },
    ],
    symptoms: ["单缸排温异常", "排烟颜色加深", "燃油消耗瞬时上升"],
    actions: [
      "确认负荷与燃油品质稳定，记录各缸排气温度差值。",
      "使用示功阀检查该缸燃烧状态，并隔离可疑喷油器。",
      "停机窗口内检查排气阀间隙及阀座密封状态。",
      "检查空冷器空气侧压差与增压器转速是否在允许范围。",
    ],
    tags: ["排气温度", "喷油器", "燃烧", "增压器"],
    relation: ["主机系统", "喷油器", "排气阀", "增压器"],
  },
  {
    id: "KB-00306",
    title: "舵机液压压力波动",
    equipment: "舵机系统",
    category: "操纵系统",
    version: "v1.9",
    updated: "2026-11-24",
    source: "设备手册 + 维修记录",
    summary:
      "舵机液压系统在转舵过程中出现压力周期性波动，可能由液压油含气、吸油管泄漏、伺服阀卡滞或蓄能器氮气压力不足引起。",
    causes: [
      { label: "系统液压油含气或液位不足", percent: 38 },
      { label: "伺服阀阀芯卡滞", percent: 35 },
      { label: "蓄能器预充压力不足", percent: 27 },
    ],
    symptoms: ["转舵压力波动", "泵组噪声增大", "操舵响应略有滞后"],
    actions: [
      "检查液压油位与回油状态，确认无乳化或明显气泡。",
      "切换备用舵机油泵，对比压力波动是否消失。",
      "检查蓄能器预充压力并执行气密性检查。",
      "如波动持续，安排伺服阀阀芯清洗与密封件检查。",
    ],
    tags: ["舵机", "液压油", "伺服阀", "压力波动"],
    relation: ["舵机系统", "液压泵组", "伺服阀", "蓄能器"],
  },
  {
    id: "KB-00412",
    title: "海水冷却系统流量不足",
    equipment: "辅助系统",
    category: "冷却系统",
    version: "v2.1",
    updated: "2026-11-20",
    source: "巡检记录 + 故障案例",
    summary:
      "海水泵出口流量或压力明显下降时，应排查海水滤器堵塞、管路气蚀、叶轮磨损及阀门未完全开启。",
    causes: [
      { label: "海水滤器堵塞", percent: 52 },
      { label: "叶轮磨损或泵体内泄漏", percent: 28 },
      { label: "吸入管路气蚀", percent: 20 },
    ],
    symptoms: ["出口压力降低", "冷却水温升高", "泵体振动增加"],
    actions: [
      "检查海水滤器压差，压差超过阈值时立即切换备用滤器。",
      "确认吸入口阀全开且液位正常，排除管路气蚀。",
      "对比备用泵运行参数，判断主泵叶轮或机械密封状态。",
      "记录冷却水进口温度，防止高温影响主机负荷。",
    ],
    tags: ["海水泵", "冷却水", "流量", "滤器"],
    relation: ["辅助系统", "海水泵", "海水滤器", "冷却器"],
  },
  {
    id: "KB-00538",
    title: "增压器异常振动与喘振",
    equipment: "主机系统",
    category: "增压系统",
    version: "v1.6",
    updated: "2026-11-18",
    source: "厂家技术通告",
    summary:
      "增压器在低负荷或快速变工况时出现周期性喘振，伴随异常振动，可能由空气滤器阻塞、叶轮积垢或废气旁通阀异常引起。",
    causes: [
      { label: "压气机叶轮积垢", percent: 44 },
      { label: "进气滤网或消音器阻塞", percent: 31 },
      { label: "废气旁通阀动作异常", percent: 25 },
    ],
    symptoms: ["增压器振动报警", "进气流量波动", "增压压力短时下降"],
    actions: [
      "保持负荷稳定，避免连续快速加减车。",
      "检查压气机进气滤网压差和叶轮积垢情况。",
      "核对废气旁通阀反馈位置与执行器动作。",
      "如振动持续，安排转子动平衡与轴承间隙检测。",
    ],
    tags: ["增压器", "喘振", "振动", "叶轮"],
    relation: ["主机系统", "增压器", "空气滤器", "旁通阀"],
  },
];

const reportsSeed = [
  {
    id: "RPT-2026-1130-08",
    title: "主机滑油压力异常诊断报告",
    ship: "“远海”轮",
    equipment: "主机系统",
    status: "done",
    statusText: "已完成",
    date: "2026-11-30 14:28",
    owner: "陈海川",
    confidence: "92%",
    summary:
      "结合近 30 分钟滑油压力、温度及泵组运行数据，初步判断为滑油泵效率下降并伴随吸油侧阻力升高。建议先切换备用泵并检查滤器压差。",
  },
  {
    id: "RPT-2026-1129-14",
    title: "2# 辅机排温异常排查报告",
    ship: "“远海”轮",
    equipment: "辅机系统",
    status: "process",
    statusText: "跟进中",
    date: "2026-11-29 18:42",
    owner: "王海峰",
    confidence: "87%",
    summary:
      "2# 辅机在 70% 负荷下 A3 缸排温高于同组平均 31°C，疑为喷油器雾化异常。已完成示功阀检查，待停机更换喷油器后复测。",
  },
  {
    id: "RPT-2026-1128-03",
    title: "舵机液压压力波动诊断",
    ship: "“远海”轮",
    equipment: "舵机系统",
    status: "done",
    statusText: "已完成",
    date: "2026-11-28 10:16",
    owner: "陈海川",
    confidence: "89%",
    summary:
      "转舵过程中压力周期性波动，现场检查确认为伺服阀阀芯轻微卡滞。清洗阀芯并更换密封件后，压力波动恢复至正常范围。",
  },
  {
    id: "RPT-2026-1126-11",
    title: "海水冷却系统流量下降分析",
    ship: "“远海”轮",
    equipment: "辅助系统",
    status: "draft",
    statusText: "草稿",
    date: "2026-11-26 16:05",
    owner: "刘海涛",
    confidence: "84%",
    summary:
      "海水泵出口压力较上周下降 8.4%，海水滤器压差升至 0.09 MPa。已建议切换备用滤器，待补充检查记录及备件消耗信息。",
  },
];

const REPORTS_STORAGE_KEY = "marine_insight_reports_v1";
const REPORT_STATUS_LABELS = { draft: "草稿", process: "跟进中", done: "已完成" };

function loadStoredReports() {
  try {
    const stored = JSON.parse(window.localStorage.getItem(REPORTS_STORAGE_KEY) || "null");
    if (Array.isArray(stored) && stored.length) {
      return stored.filter((report) => report && report.id && REPORT_STATUS_LABELS[report.status]).map((report) => ({
        ...report,
        statusText: REPORT_STATUS_LABELS[report.status],
      }));
    }
  } catch {
    /* 本地存储不可用时使用内置报告 */
  }
  return reportsSeed.map((report) => ({ ...report }));
}

function saveReports() {
  try {
    window.localStorage.setItem(REPORTS_STORAGE_KEY, JSON.stringify(state.reports));
  } catch {
    showToast("浏览器存储不可用，报告状态未能保存", "error");
  }
}

function updateReportStatus(reportId, status) {
  if (!REPORT_STATUS_LABELS[status]) return;
  const report = state.reports.find((item) => item.id === reportId);
  if (!report) return;
  report.status = status;
  report.statusText = REPORT_STATUS_LABELS[status];
  state.selectedReport = reportId;
  saveReports();
  renderReports();
  showToast(`报告状态已更新为“${report.statusText}”`);
}

const equipmentData = [
  {
    id: "main-engine",
    name: "主机滑油系统",
    code: "ME-LUBE-01",
    status: "warning",
    statusText: "关注",
    reading: "0.18",
    unit: "MPa",
    label: "供油压力",
    delta: "较阈值低 18%",
    metric: "pressure",
    spark: "0,24 10,22 19,25 28,20 38,21 48,14 58,18 68,12 78,17 88,23 100,27",
  },
  {
    id: "turbocharger",
    name: "主增压器",
    code: "TC-A-01",
    status: "normal",
    statusText: "正常",
    reading: "12,680",
    unit: "r/min",
    label: "转子转速",
    delta: "波动范围 1.8%",
    metric: "vibration",
    spark: "0,18 10,20 19,17 28,19 38,16 48,18 58,15 68,18 78,16 88,17 100,15",
  },
  {
    id: "steering",
    name: "舵机液压系统",
    code: "ST-HYD-02",
    status: "normal",
    statusText: "正常",
    reading: "16.2",
    unit: "MPa",
    label: "工作压力",
    delta: "波动范围 0.4%",
    metric: "pressure",
    spark: "0,19 10,15 19,17 28,16 38,18 48,15 58,17 68,16 78,15 88,17 100,16",
  },
  {
    id: "cooling",
    name: "海水冷却系统",
    code: "SW-CLG-01",
    status: "danger",
    statusText: "告警",
    reading: "38.6",
    unit: "m³/h",
    label: "冷却流量",
    delta: "较基线低 12.3%",
    metric: "flow",
    spark: "0,13 10,14 19,15 28,15 38,18 48,17 58,21 68,23 78,22 88,25 100,27",
  },
];

const initialChat = [];
const CONVERSATION_STORAGE_KEY = "marine_insight_conversations_v1";

function loadConversationHistory() {
  try {
    const parsed = JSON.parse(window.localStorage.getItem(CONVERSATION_STORAGE_KEY) || "[]");
    return Array.isArray(parsed) ? parsed.filter((item) => item && Array.isArray(item.messages)) : [];
  } catch {
    return [];
  }
}

function saveConversationHistory() {
  try {
    window.localStorage.setItem(CONVERSATION_STORAGE_KEY, JSON.stringify(state.conversations));
  } catch {
    showToast("浏览器存储不可用，历史对话未能保存", "error");
  }
}

const state = {
  page: "diagnosis",
  chat: [...initialChat],
  conversations: loadConversationHistory(),
  activeConversationId: null,
  thinking: false,
  draft: "",
  deepSearch: true,
  knowledgeFilter: "全部",
  knowledgeSearch: "",
  knowledgeItems: [...knowledgeEntries],
  knowledgeTotal: knowledgeEntries.length,
  knowledgePage: 1,
  knowledgeLimit: 20,
  knowledgeLoading: false,
  selectedEquipment: "main-engine",
  chartMetric: "pressure",
  reports: loadStoredReports(),
  selectedReport: loadStoredReports()[0]?.id || reportsSeed[0].id,
  monitorRefreshedAt: "14:31:52",
  monitoringData: null,
  monitoringAlerts: null,
  monitoringSource: "simulation",
  graphEntry: "KB-00184",
  graphData: null,
  graphStats: null,
  graphLoading: false,
  graphError: "",
};

const pageMeta = {
  diagnosis: { label: "智能诊断", cta: "" },
  knowledge: { label: "故障知识库" },
  graph: { label: "知识图谱" },
  monitoring: { label: "设备监测" },
  reports: { label: "诊断报告" },
  sources: { label: "数据源管理" },
  settings: { label: "系统设置" },
};

const pageContent = document.getElementById("page-content");
const pageCrumb = document.getElementById("page-crumb");
const toastStack = document.getElementById("toast-stack");
const modalRoot = document.getElementById("modal-root");

function showToast(message, type = "success") {
  const toast = document.createElement("div");
  toast.className = `toast ${type === "error" ? "error" : ""}`;
  toast.innerHTML = `${icon(type === "error" ? "alert" : "check")}<span>${escapeHtml(message)}</span>`;
  toastStack.appendChild(toast);
  window.setTimeout(() => {
    toast.classList.add("leaving");
    window.setTimeout(() => toast.remove(), 220);
  }, 3200);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function pageHead(_eyebrow, title, subtitle, actions = "") {
  return `
    <div class="page-head">
      <div class="page-title-group">
        <h1>${title}</h1>
        <p>${subtitle}</p>
      </div>
      ${actions ? `<div class="page-actions">${actions}</div>` : ""}
    </div>`;
}

function renderDiagnosis() {
  const hasChat = state.chat.length > 0;
  pageContent.innerHTML = `
    <div class="diagnosis-layout">
      <div class="diagnosis-main">
        <div class="diagnosis-toolbar">
          <div class="diagnosis-toolbar-title"><strong>故障诊断</strong><span>${hasChat ? "当前对话 " + state.chat.length + " 条消息" : "输入故障现象，检索知识库并生成处置建议"}</span></div>
          <div class="diagnosis-toolbar-actions">
            <button class="button button-primary" type="button" data-action="new-conversation">${icon("plus")} 新建对话</button>
            <button class="button" type="button" data-action="history-conversations">${icon("clock")} 历史对话<span class="button-count">${state.conversations.length}</span></button>
            ${hasChat ? `<button class="button" type="button" data-action="export-answer">${icon("download")} 导出答案</button>` : ""}
          </div>
        </div>
        <section class="welcome-card ${hasChat ? "hidden" : ""}" id="welcome-card">
          <div class="welcome-inner">
            <div class="ai-label">设备故障智能诊断</div>
            <h1>请输入设备名称、故障现象或报警信息</h1>
            <p class="welcome-lead">
              系统将检索故障知识库并关联设备运行数据，返回可能原因和排查建议。
            </p>
            <div class="capability-row">
              <span>知识库：${(backend.knowledgeCount || 645).toLocaleString()} 条</span>
              <span>实时数据：已接入</span>
              <span>结果来源：可追溯</span>
            </div>
            <div class="suggestion-title">常见问题</div>
            <div class="suggestion-grid">
              <button class="suggestion-card" data-suggest="主机滑油压力持续偏低，伴随滑油温度升高，可能是什么原因？">
                <span class="suggestion-icon">${icon("activity")}</span>
                <span class="suggestion-copy">
                  <strong>滑油压力异常</strong>
                  <span>排查泵组、滤器及轴瓦间隙</span>
                </span>
              </button>
              <button class="suggestion-card" data-suggest="主机单缸排气温度高于其他缸 35°C，应该如何排查？">
                <span class="suggestion-icon">${icon("trending")}</span>
                <span class="suggestion-copy">
                  <strong>排气温度偏高</strong>
                  <span>分析喷油与燃烧状态</span>
                </span>
              </button>
              <button class="suggestion-card" data-suggest="转舵时舵机液压压力周期性波动，是什么原因？">
                <span class="suggestion-icon">${icon("wrench")}</span>
                <span class="suggestion-copy">
                  <strong>舵机压力波动</strong>
                  <span>定位液压系统与伺服阀</span>
                </span>
              </button>
              <button class="suggestion-card" data-suggest="海水冷却泵流量下降，出口压力偏低，请给出处置建议。">
                <span class="suggestion-icon">${icon("refresh")}</span>
                <span class="suggestion-copy">
                  <strong>冷却流量不足</strong>
                  <span>核对滤器与泵组效能</span>
                </span>
              </button>
            </div>
            <div class="welcome-footnote">
              回答仅供辅助决策。涉及拆检和重要操作时，请同步轮机长及安全负责人。
            </div>
          </div>
        </section>

        <section class="conversation ${hasChat ? "visible" : ""}" id="conversation">
          <div class="chat-thread" id="chat-thread"></div>
        </section>

        <form class="composer" id="composer-form">
          <textarea id="composer-input" rows="1" aria-label="输入故障问题" placeholder="请输入设备名称、故障现象或报警信息">${escapeHtml(state.draft)}</textarea>
          <div class="composer-bar">
            <div class="composer-tools">
              <button class="composer-tool" type="button" data-action="attach" aria-label="上传附件">${icon("paperclip")}</button>
              <button class="composer-tool" type="button" data-action="voice" aria-label="语音输入">${icon("mic")}</button>
              <button class="composer-tool deep-toggle ${state.deepSearch ? "active" : ""}" type="button" data-action="toggle-deep">
                ${icon("search")} 深度检索
              </button>
            </div>
            <div class="composer-submit">
              <span class="composer-hint">Enter 发送，Shift + Enter 换行</span>
              <button class="send-button" type="submit" aria-label="发送问题" ${!state.draft.trim() ? "disabled" : ""}>
                ${icon("send")}<span>发送问题</span>
              </button>
            </div>
          </div>
        </form>
      </div>
      ${renderContextPanel()}
    </div>`;

  if (hasChat) renderChatThread();
}

function renderContextPanel() {
  return `
    <aside class="context-panel">
      <section class="side-card">
        <div class="side-card-header">
          <strong>设备运行状态</strong>
          <span class="live-tag">实时数据</span>
        </div>
        <div class="panel-vessel"><strong>“远海”轮</strong><span>IMO 9831641</span></div>
        <div class="device-list">
          <div class="device-list-head"><span>设备名称</span><span>状态</span><span>测量值</span></div>
          <div class="device-row warning">
            <span class="device-state"></span>
            <span class="device-copy"><strong>主机滑油系统</strong><span>供油压力偏低</span></span>
            <span class="device-reading">0.18<small>MPa</small></span>
          </div>
          <div class="device-row">
            <span class="device-state"></span>
            <span class="device-copy"><strong>主增压器</strong><span>运行参数稳定</span></span>
            <span class="device-reading">12,680<small>r/min</small></span>
          </div>
          <div class="device-row danger">
            <span class="device-state"></span>
            <span class="device-copy"><strong>海水冷却系统</strong><span>流量低于基线</span></span>
            <span class="device-reading">38.6<small>m³/h</small></span>
          </div>
        </div>
      </section>
      <section class="side-card">
        <div class="side-card-header"><strong>知识库概况</strong><span>已同步</span></div>
        <div class="overview-list">
          <div><span>知识条目</span><strong>${(backend.knowledgeCount || 645).toLocaleString()} 条</strong></div>
          <div><span>图谱实体</span><strong>${(backend.graph?.entity_count || 1096).toLocaleString()} 个</strong></div>
          <div><span>图谱关系</span><strong>${(backend.graph?.relation_count || 7248).toLocaleString()} 条</strong></div>
          <div><span>最近同步</span><strong>2 分钟前</strong></div>
        </div>
      </section>
      <div class="safety-card">
        <strong>安全操作提醒</strong>
        <p>执行拆检前请完成风险评估，并确认备用设备处于可用状态。</p>
      </div>
    </aside>`;
}

function renderChatThread() {
  const thread = document.getElementById("chat-thread");
  if (!thread) return;
  let html = "";
  state.chat.forEach((message) => {
    if (message.role === "user") {
      html += `
        <div class="chat-message user">
          <div class="message-body">${escapeHtml(message.text)}</div>
        </div>`;
    } else {
      html += `
        <div class="chat-message assistant">
          <span class="message-avatar">${icon("ship")}</span>
          <div class="message-body">
            <div class="message-meta">
              <strong>船擎智检</strong>
              <span class="model-tag">专业诊断模式</span>
              <span>${icon("clock")} ${message.time || "刚刚"}</span>
            </div>
            ${renderAnswer(message.answer)}
          </div>
        </div>`;
    }
  });
  if (state.thinking) {
    html += `
      <div class="chat-message assistant" id="thinking-message">
        <span class="message-avatar">${icon("ship")}</span>
        <div class="message-body">
          <div class="message-meta"><strong>船擎智检</strong><span>正在检索 ${(backend.knowledgeCount || 645).toLocaleString()} 条知识</span></div>
          <div class="message-text">
            <p style="margin-bottom:5px">正在匹配故障现象与设备关系…</p>
            <span class="typing-indicator"><span></span><span></span><span></span></span>
          </div>
        </div>
      </div>`;
  }
  thread.innerHTML = html;
  requestAnimationFrame(() => window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" }));
}

function renderAnswer(answer) {
  const causes = answer.causes
    .map(
      (cause) => `
        <div class="cause-row">
          <div>
            <div class="cause-label"><i></i>${escapeHtml(cause.label)}</div>
            <div class="cause-track"><span style="--cause-width:${cause.percent}%"></span></div>
          </div>
          <span class="cause-percent">${cause.percent}%</span>
        </div>`,
    )
    .join("");
  const actions = answer.actions
    .map(
      (action, index) => `
        <label class="check-item">
          <input type="checkbox" data-check-action>
          <span class="fake-check">${icon("check")}</span>
          <span class="check-copy"><strong>${index + 1}.</strong> ${escapeHtml(action)}</span>
        </label>`,
    )
    .join("");
  const sources = answer.sources.map((source) => `<span class="source-chip">${icon("link")}${escapeHtml(source)}</span>`).join("");
  const liveMetrics = (answer.live_metrics || []).map((metric) => {
    const statusText = { normal: "正常", warning: "关注", danger: "告警" }[metric.status] || "正常";
    const threshold = metric.min !== undefined && metric.max !== undefined ? `${metric.min}–${metric.max} ${metric.unit}` : "";
    return `
      <div class="live-metric ${metric.status}">
        <span class="live-dot"></span>
        <div class="live-metric-main">
          <strong>${escapeHtml(metric.name)}</strong>
          <span>${metric.value} ${metric.unit}</span>
        </div>
        <div class="live-metric-side">
          <em>${statusText}</em>
          ${threshold ? `<small>阈值 ${escapeHtml(threshold)}</small>` : ""}
        </div>
      </div>`;
  }).join("");
  const liveSection = liveMetrics
    ? `<div class="answer-section">
        <div class="answer-section-title">${icon("activity")} 实时工况依据</div>
        <div class="live-metrics">${liveMetrics}</div>
      </div>`
    : "";

  return `
    <div class="message-text">
      <p>${escapeHtml(answer.intro)}</p>
    </div>
    <div class="diagnosis-answer">
      <div class="answer-top">
        <div class="answer-title">
          <span class="answer-icon">${icon("activity")}</span>
          <div>
            <strong>${escapeHtml(answer.title)}</strong>
            <span>${answer.retriever === "hybrid" ? "关键词 + 语义 + 知识图谱融合检索" : answer.retriever ? `检索引擎：${escapeHtml(answer.retriever)}` : "知识库检索"}${answer.model_provider === "local" ? " · 本地 Qwen2.5-0.5B" : answer.model ? ` · ${escapeHtml(answer.model)}` : ""}${answer.elapsed_ms ? ` · 响应 ${(answer.elapsed_ms / 1000).toFixed(1)}s` : ""}</span>
          </div>
        </div>
        <div class="confidence"><span>诊断置信度</span><strong>${answer.confidence}%</strong></div>
      </div>
      <div class="answer-content">
        <p>${escapeHtml(answer.assessment)}</p>
        <div class="answer-section">
          <div class="answer-section-title">${icon("activity")} 可能原因排序</div>
          <div class="cause-list">${causes}</div>
        </div>
        ${liveSection}
        <div class="reason-box"><strong>判断依据：</strong>${escapeHtml(answer.reason)}</div>
        <div class="answer-section">
          <div class="answer-section-title">${icon("wrench")} 建议处置步骤</div>
          <div class="check-list">${actions}</div>
        </div>
        <div class="answer-section">
          <div class="answer-section-title">${icon("book")} 参考来源</div>
          <div class="source-list">${sources}</div>
        </div>
        <div class="safety-note">${icon("shield")} 若压力继续下降或出现金属磨屑，请立即降低负荷并联系值班轮机员。</div>
      </div>
      <div class="answer-actions">
        <button class="button button-primary" data-action="generate-order">${icon("report")} 生成维修工单</button>
        <button class="button" data-action="copy-answer">${icon("copy")} 复制建议</button>
        <button class="button button-ghost" data-action="follow-up">${icon("chat")} 继续追问</button>
        <div class="answer-feedback">
          此回答有帮助吗？
          <button class="feedback-button" data-action="feedback-good" aria-label="有帮助">${icon("check")}</button>
          <button class="feedback-button" data-action="feedback-bad" aria-label="没有帮助">${icon("more")}</button>
        </div>
      </div>
    </div>`;
}

function renderKnowledge() {
  const rows = state.knowledgeItems
    .map(
      (entry) => `
        <tr data-knowledge-id="${entry.id}">
          <td>
            <div class="knowledge-name">
              <span class="document-icon">${icon("file")}</span>
              <span>
                <strong>${escapeHtml(entry.title)}</strong>
                <small>${entry.id} · ${escapeHtml(entry.source)}</small>
              </span>
            </div>
          </td>
          <td><span class="tag tag-teal">${escapeHtml(entry.equipment)}</span></td>
          <td>${escapeHtml(entry.category)}</td>
          <td>${entry.version}</td>
          <td>${entry.updated}</td>
          <td><span class="source-status">已索引</span></td>
          <td><button class="table-action" data-knowledge-id="${entry.id}" aria-label="查看详情">${icon("more")}</button></td>
        </tr>`,
    )
    .join("");

  pageContent.innerHTML = `
    ${pageHead(
      "KNOWLEDGE GRAPH",
      "故障知识库",
      "沉淀设备手册、故障案例和维修记录，构建可检索、可追溯的船机知识资产。",
      `<button class="button" data-action="export-knowledge">${icon("download")} 导出目录</button>
       <button class="button button-primary" data-action="import-knowledge">${icon("plus")} 导入知识</button>`,
    )}
    <div class="stats-grid">
      <div class="stat-card" style="--stat-accent:#dff7f2;--stat-color:#087f78;--stat-bg:#eefcf9">
        <div class="stat-top"><span>知识条目</span><span class="stat-icon">${icon("database")}</span></div>
        <div class="stat-value"><strong>${state.knowledgeTotal}</strong><span>条</span></div>
        <div class="stat-foot"><em>+24</em> 较上月</div>
      </div>
      <div class="stat-card" style="--stat-accent:#e3efff;--stat-color:#3576c8;--stat-bg:#eff6ff">
        <div class="stat-top"><span>知识实体</span><span class="stat-icon">${icon("link")}</span></div>
        <div class="stat-value"><strong>${Math.round(state.knowledgeTotal * 2.7)}</strong><span>个关系</span></div>
        <div class="stat-foot"><em>98.2%</em> 关系完整度</div>
      </div>
      <div class="stat-card" style="--stat-accent:#fff1d8;--stat-color:#b56f09;--stat-bg:#fff8eb">
        <div class="stat-top"><span>故障案例</span><span class="stat-icon">${icon("alert")}</span></div>
        <div class="stat-value"><strong>${Math.round(state.knowledgeTotal * 0.46)}</strong><span>例</span></div>
        <div class="stat-foot"><em>+12</em> 本月新增</div>
      </div>
      <div class="stat-card" style="--stat-accent:#f5e8ff;--stat-color:#8e5ab5;--stat-bg:#f9f3ff">
        <div class="stat-top"><span>最近同步</span><span class="stat-icon">${icon("refresh")}</span></div>
        <div class="stat-value"><strong>2</strong><span>分钟前</span></div>
        <div class="stat-foot">当前版本 <em>2026.11.30</em></div>
      </div>
    </div>
    <section class="knowledge-card">
      <div class="knowledge-toolbar">
        <div class="toolbar-search">
          ${icon("search")}
          <input id="knowledge-search" type="search" value="${escapeHtml(state.knowledgeSearch)}" placeholder="搜索设备、故障现象或知识标签…" />
        </div>
        <div class="filter-row">
          ${["全部", "动力系统", "操纵系统", "冷却系统", "辅助设备", "增压系统"]
            .map(
              (category) =>
                `<button class="filter-chip ${state.knowledgeFilter === category ? "active" : ""}" data-knowledge-filter="${category}">${category}</button>`,
            )
            .join("")}
          <button class="filter-chip" data-action="filter-info">${icon("filter")} 筛选</button>
        </div>
      </div>
      ${
        rows
          ? `<div style="overflow-x:auto"><table class="knowledge-table">
              <thead>
                <tr>
                  <th style="width:38%">知识条目</th>
                  <th>适用设备</th>
                  <th>知识分类</th>
                  <th>版本</th>
                  <th>更新时间</th>
                  <th>索引状态</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>${rows}</tbody>
            </table></div>
            <div class="table-footer">
              <span>共 ${state.knowledgeTotal} 条结果 · 第 ${state.knowledgePage} / ${Math.max(1, Math.ceil(state.knowledgeTotal / state.knowledgeLimit))} 页</span>
              <div class="pagination">
                <button class="page-number" data-knowledge-page="${Math.max(1, state.knowledgePage - 1)}" ${state.knowledgePage === 1 ? "disabled" : ""}>‹</button>
                ${Array.from({ length: Math.min(3, Math.max(1, Math.ceil(state.knowledgeTotal / state.knowledgeLimit))) }, (_, index) => {
                  const page = index + 1;
                  return `<button class="page-number ${page === state.knowledgePage ? "active" : ""}" data-knowledge-page="${page}">${page}</button>`;
                }).join("")}
                <button class="page-number" data-knowledge-page="${Math.min(Math.max(1, Math.ceil(state.knowledgeTotal / state.knowledgeLimit)), state.knowledgePage + 1)}" ${state.knowledgePage >= Math.ceil(state.knowledgeTotal / state.knowledgeLimit) ? "disabled" : ""}>›</button>
              </div>
            </div>`
          : `<div class="empty-state"><div><span class="empty-state-icon">${icon("search")}</span><strong>没有找到匹配的知识</strong><p>尝试更换关键词或选择其他分类。</p></div></div>`
      }
    </section>`;
}

async function loadKnowledge() {
  const needle = state.knowledgeSearch.trim();
  if (!backend.online) {
    const filtered = knowledgeEntries.filter((entry) => {
      const filterMatch = state.knowledgeFilter === "全部" || entry.category === state.knowledgeFilter;
      const searchMatch =
        !needle ||
        `${entry.title} ${entry.equipment} ${entry.tags.join(" ")} ${entry.summary}`.toLowerCase().includes(needle.toLowerCase());
      return filterMatch && searchMatch;
    });
    state.knowledgeItems = filtered;
    state.knowledgeTotal = filtered.length;
    state.knowledgePage = 1;
    if (state.page === "knowledge") renderKnowledge();
    return;
  }
  state.knowledgeLoading = true;
  try {
    const params = new URLSearchParams({
      query: needle,
      category: state.knowledgeFilter,
      limit: String(state.knowledgeLimit),
      offset: String((state.knowledgePage - 1) * state.knowledgeLimit),
    });
    const response = await fetch(`${API_BASE}/api/knowledge?${params.toString()}`);
    if (!response.ok) throw new Error("load failed");
    const data = await response.json();
    state.knowledgeItems = data.items || [];
    state.knowledgeTotal = data.total || 0;
    if (state.page === "knowledge") renderKnowledge();
  } catch {
    state.knowledgeItems = [...knowledgeEntries];
    state.knowledgeTotal = knowledgeEntries.length;
    if (state.page === "knowledge") renderKnowledge();
  } finally {
    state.knowledgeLoading = false;
  }
}

function renderSparkline(points, index) {
  const area = `${points} 100,33 0,33`;
  return `
    <svg class="sparkline" viewBox="0 0 100 33" preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <linearGradient id="spark${index}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#0e9e92" stop-opacity=".18" />
          <stop offset="1" stop-color="#0e9e92" stop-opacity="0" />
        </linearGradient>
      </defs>
      <path class="area" d="M${area}" />
      <polyline class="line" points="${points}" />
    </svg>`;
}

function renderEquipmentCard(item, index) {
  return `
    <button class="equipment-card ${item.status} ${state.selectedEquipment === item.id ? "active" : ""}" data-equipment="${item.id}">
      <div class="equipment-top">
        <span class="equipment-identity">
          <span class="equipment-icon">${icon(index === 0 ? "activity" : index === 1 ? "refresh" : index === 2 ? "settings" : "wrench")}</span>
          <span><strong>${item.name}</strong><small>${item.code}</small></span>
        </span>
        <span class="equipment-status">${item.statusText}</span>
      </div>
      <div class="equipment-reading">
        <strong>${item.reading}<small>${item.unit}</small></strong>
        <span>${item.label} · <em>${item.delta}</em></span>
      </div>
      ${renderSparkline(item.spark, index)}
    </button>`;
}

function chartSeries(metric) {
  const series = {
    pressure: {
      title: "主机滑油压力趋势",
      subtitle: "过去 60 分钟 · 采样间隔 1 分钟",
      unit: "MPa",
      min: 0.1,
      max: 0.35,
      threshold: 0.22,
      values: [0.29, 0.28, 0.3, 0.27, 0.28, 0.25, 0.26, 0.24, 0.25, 0.22, 0.24, 0.21, 0.19, 0.22, 0.2, 0.18, 0.19, 0.17, 0.18, 0.2],
    },
    temperature: {
      title: "主机滑油温度趋势",
      subtitle: "过去 60 分钟 · 采样间隔 1 分钟",
      unit: "°C",
      min: 45,
      max: 75,
      threshold: 68,
      values: [54, 55, 55, 56, 57, 58, 58, 59, 61, 62, 63, 65, 64, 66, 67, 68, 69, 69, 70, 71],
    },
    vibration: {
      title: "主增压器振动趋势",
      subtitle: "过去 60 分钟 · 采样间隔 1 分钟",
      unit: "mm/s",
      min: 0,
      max: 8,
      threshold: 6,
      values: [3.1, 3.2, 3.1, 2.9, 3.4, 3.2, 3.5, 3.3, 3.1, 3.4, 3.6, 3.3, 3.5, 3.7, 3.4, 3.2, 3.3, 3.5, 3.4, 3.3],
    },
  };
  return series[metric] || series.pressure;
}

function makeMainChart(metric) {
  const data = chartSeries(metric);
  const left = 44;
  const right = 18;
  const top = 18;
  const bottom = 35;
  const width = 660;
  const height = 245;
  const innerW = width - left - right;
  const innerH = height - top - bottom;
  const pointY = (v) => top + ((data.max - v) / (data.max - data.min)) * innerH;
  const points = data.values
    .map((v, i) => `${left + (i / (data.values.length - 1)) * innerW},${pointY(v)}`)
    .join(" ");
  const area = `${points} ${left + innerW},${top + innerH} ${left},${top + innerH}`;
  const thresholdY = pointY(data.threshold);
  const labels = [0, 10, 20, 30, 40, 50, 60].map((minute, index) => {
    const x = left + (index / 6) * innerW;
    return `<text class="chart-axis-label" x="${x}" y="${height - 8}" text-anchor="middle">${minute === 60 ? "现在" : `${minute}分`}</text>`;
  });
  const grid = Array.from({ length: 5 }, (_, i) => {
    const y = top + (i / 4) * innerH;
    const value = data.max - (i / 4) * (data.max - data.min);
    return `<line class="chart-grid-line" x1="${left}" x2="${left + innerW}" y1="${y}" y2="${y}" />
      <text class="chart-axis-label" x="${left - 8}" y="${y + 3}" text-anchor="end">${value.toFixed(metric === "vibration" ? 0 : 2)}</text>`;
  }).join("");
  return `
    <svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-label="${data.title}">
      <defs>
        <linearGradient id="chartGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#13a99c" stop-opacity=".18" />
          <stop offset="1" stop-color="#13a99c" stop-opacity="0" />
        </linearGradient>
      </defs>
      ${grid}
      <line class="threshold-line" x1="${left}" x2="${left + innerW}" y1="${thresholdY}" y2="${thresholdY}" />
      <text class="chart-axis-label" x="${left + innerW - 1}" y="${thresholdY - 5}" text-anchor="end" fill="#c7801c">预警阈值 ${data.threshold}${data.unit}</text>
      <polygon class="chart-area" points="${area}" />
      <polyline class="chart-line" points="${points}" />
      ${data.values
        .filter((_, index) => index % 4 === 0)
        .map((v, index) => `<circle class="chart-point" cx="${left + ((index * 4) / (data.values.length - 1)) * innerW}" cy="${pointY(v)}" r="2.5" />`)
        .join("")}
      ${labels.join("")}
    </svg>
    <div class="chart-tooltip">14:30:00<br><strong>${data.values[data.values.length - 1]} ${data.unit}</strong></div>`;
}

function renderMonitoring() {
  const chart = chartSeries(state.chartMetric);
  const equipment = state.monitoringData || equipmentData;
  const alerts = state.monitoringAlerts || [
    { level: "danger", title: "滑油压力低于预警阈值", detail: "ME-LUBE-01 当前 0.18 MPa，持续 12 分钟。", time: "14:20:16" },
    { level: "warning", title: "海水泵流量偏离基线", detail: "SW-CLG-01 当前 38.6 m³/h，较 7 日均值下降 12.3%。", time: "14:18:42" },
    { level: "info", title: "增压器工况切换完成", detail: "主机负荷由 65% 下调至 58%，运行状态平稳。", time: "14:12:08" },
  ];
  const alertColor = { danger: "#e65a5a", warning: "#eda934", info: "#74a8d9" };
  const alertsHtml = alerts
    .map(
      (alert) => `
        <div class="alert-item" style="--alert-color:${alertColor[alert.level] || "#74a8d9"}">
          <strong>${escapeHtml(alert.title)}</strong>
          <p>${escapeHtml(alert.detail)}</p>
          <span class="alert-time">${icon("clock")} ${escapeHtml(alert.time)}</span>
        </div>`,
    )
    .join("");
  const warnCount = alerts.filter((alert) => alert.level === "warning" || alert.level === "danger").length;
  pageContent.innerHTML = `
    ${pageHead(
      "LIVE MONITORING",
      "设备监测",
      "汇聚关键设备实时参数，提前识别异常趋势并联动智能诊断。",
      `<button class="button" data-action="export-monitoring">${icon("download")} 导出数据</button>
       <button class="button button-primary" data-action="refresh-monitoring">${icon("refresh")} 刷新数据</button>`,
    )}
    <div class="monitoring-banner">
      <span class="monitoring-banner-icon">${icon("alert")}</span>
      <div class="monitoring-banner-copy">
        <strong>检测到 ${warnCount} 项参数偏离基线</strong>
        <span>数据源：${state.monitoringSource === "simulation" ? "船端模拟工况" : "外部实时接口"} · 最后更新 ${state.monitorRefreshedAt}。</span>
      </div>
      <button class="button button-small" data-action="diagnose-alert">${icon("activity")} 智能诊断</button>
    </div>
    <div class="equipment-grid">
      ${equipment.map(renderEquipmentCard).join("")}
    </div>
    <div class="monitor-layout">
      <section class="chart-card">
        <div class="chart-header">
          <div>
            <strong>${chart.title}</strong>
            <span>${chart.subtitle} · 最后更新 ${state.monitorRefreshedAt}</span>
          </div>
          <div class="chart-tabs">
            <button class="chart-tab ${state.chartMetric === "pressure" ? "active" : ""}" data-chart-metric="pressure">滑油压力</button>
            <button class="chart-tab ${state.chartMetric === "temperature" ? "active" : ""}" data-chart-metric="temperature">滑油温度</button>
            <button class="chart-tab ${state.chartMetric === "vibration" ? "active" : ""}" data-chart-metric="vibration">增压器振动</button>
          </div>
        </div>
        <div class="main-chart" id="main-chart">${makeMainChart(state.chartMetric)}</div>
      </section>
      <aside class="alert-panel">
        <div class="alert-panel-header">
          <strong>实时事件</strong>
          <span>${warnCount} 条待关注</span>
        </div>
        <div class="alert-list">${alertsHtml}</div>
        <div style="padding:0 14px 14px">
          <div class="sensor-summary">
            <div><span>今日采样</span><strong>86.4万</strong></div>
            <div><span>异常检测</span><strong>12</strong></div>
            <div><span>数据完整率</span><strong>99.8%</strong></div>
          </div>
        </div>
      </aside>
    </div>`;
}

function statusClass(status) {
  return status === "done" ? "status-done" : status === "process" ? "status-process" : "status-draft";
}

function renderReports() {
  let selected = state.reports.find((report) => report.id === state.selectedReport) || state.reports[0];
  state.selectedReport = selected.id;
  const closedCount = state.reports.filter((report) => report.status === "done").length;
  const closureRate = state.reports.length ? Math.round((closedCount / state.reports.length) * 1000) / 10 : 0;
  const rows = state.reports
    .map(
      (report) => `
        <tr data-report-id="${report.id}" class="${report.id === state.selectedReport ? "selected" : ""}">
          <td>
            <div class="report-name">
              <strong>${escapeHtml(report.title)}</strong>
              <span>${report.id}</span>
            </div>
          </td>
          <td>${escapeHtml(report.equipment)}</td>
          <td>
            <select class="report-status-select ${statusClass(report.status)}" data-report-status="${escapeHtml(report.id)}" aria-label="修改“${escapeHtml(report.title)}”的状态">
              ${Object.entries(REPORT_STATUS_LABELS).map(([value, label]) => `<option value="${value}" ${report.status === value ? "selected" : ""}>${label}</option>`).join("")}
            </select>
          </td>
          <td>${report.date}</td>
          <td>${escapeHtml(report.owner)}</td>
          <td><button class="table-action" aria-label="更多操作">${icon("more")}</button></td>
        </tr>`,
    )
    .join("");
  pageContent.innerHTML = `
    ${pageHead(
      "DIAGNOSIS REPORTS",
      "诊断报告",
      "集中管理故障诊断记录、处置步骤和复盘结论，支持工单协同与归档。",
      `<button class="button" data-action="export-reports">${icon("download")} 批量导出</button>
       <button class="button button-primary" data-action="new-report">${icon("plus")} 新建报告</button>`,
    )}
    <div class="stats-grid">
      <div class="stat-card" style="--stat-accent:#dff7f2;--stat-color:#087f78;--stat-bg:#eefcf9">
        <div class="stat-top"><span>本月报告</span><span class="stat-icon">${icon("report")}</span></div>
        <div class="stat-value"><strong>${state.reports.length}</strong><span>份</span></div>
        <div class="stat-foot"><em>实时</em> 当前登记报告</div>
      </div>
      <div class="stat-card" style="--stat-accent:#e3efff;--stat-color:#3576c8;--stat-bg:#eff6ff">
        <div class="stat-top"><span>已闭环</span><span class="stat-icon">${icon("check")}</span></div>
        <div class="stat-value"><strong>${closedCount}</strong><span>份</span></div>
        <div class="stat-foot"><em>${closureRate}%</em> 闭环率</div>
      </div>
      <div class="stat-card" style="--stat-accent:#fff1d8;--stat-color:#b56f09;--stat-bg:#fff8eb">
        <div class="stat-top"><span>平均诊断耗时</span><span class="stat-icon">${icon("clock")}</span></div>
        <div class="stat-value"><strong>2.4</strong><span>分钟</span></div>
        <div class="stat-foot"><em>缩短 36%</em> 较人工检索</div>
      </div>
      <div class="stat-card" style="--stat-accent:#f5e8ff;--stat-color:#8e5ab5;--stat-bg:#f9f3ff">
        <div class="stat-top"><span>建议采纳率</span><span class="stat-icon">${icon("shield")}</span></div>
        <div class="stat-value"><strong>92.1</strong><span>%</span></div>
        <div class="stat-foot"><em>+3.8%</em> 较上月</div>
      </div>
    </div>
    <div class="reports-grid">
      <section class="report-list-card">
        <div class="source-table-head">
          <strong>全部诊断报告</strong>
          <button class="button button-small" data-action="report-filter">${icon("filter")} 筛选</button>
        </div>
        <table class="report-table">
          <thead><tr><th>报告名称</th><th>设备系统</th><th>状态</th><th>创建时间</th><th>负责人</th><th></th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
        <div class="table-footer">
          <span>显示 ${state.reports.length} 份报告</span>
          <div class="pagination"><button class="page-number active">1</button><button class="page-number">2</button></div>
        </div>
      </section>
      <aside class="report-preview">
        <div class="preview-cover">
          <small>诊断报告预览</small>
          <strong>${escapeHtml(selected.title)}</strong>
          <span>${selected.id} · ${selected.date}</span>
        </div>
        <div class="preview-body">
          <div class="preview-meta-grid">
            <div class="preview-meta"><span>所属船舶</span><strong>${escapeHtml(selected.ship)}</strong></div>
            <div class="preview-meta"><span>设备系统</span><strong>${escapeHtml(selected.equipment)}</strong></div>
            <div class="preview-meta"><span>诊断置信度</span><strong>${selected.confidence}</strong></div>
            <div class="preview-meta"><span>报告状态</span><strong>${selected.statusText}</strong></div>
          </div>
          <div class="preview-summary">
            <strong>诊断摘要</strong>
            <p>${escapeHtml(selected.summary)}</p>
          </div>
          <div class="preview-footer">
            <button class="button button-dark" data-action="preview-report">${icon("external")} 查看全文</button>
            <button class="button" data-action="download-report">${icon("download")} 下载</button>
          </div>
        </div>
      </aside>
    </div>`;
}

function renderSources() {
  pageContent.innerHTML = `
    ${pageHead(
      "DATA SOURCES",
      "数据源管理",
      "管理设备手册、故障案例和实时传感器数据，查看接入与同步状态。",
      `<button class="button" data-action="sync-all">${icon("refresh")} 同步全部</button>
       <button class="button button-primary" data-action="add-source">${icon("plus")} 添加数据源</button>`,
    )}
    <div class="source-grid">
      <article class="source-card">
        <div class="source-card-top">
          <span class="source-type-icon">${icon("database")}</span>
          <span class="sync-badge">同步正常</span>
        </div>
        <h3>设备技术文档</h3>
        <p>主机、舵机、辅机及辅助系统手册与厂家技术通告。</p>
        <div class="source-stats">
          <span><strong>486</strong>份文档</span>
          <span><strong>2.8 GB</strong>存储占用</span>
        </div>
      </article>
      <article class="source-card">
        <div class="source-card-top">
          <span class="source-type-icon">${icon("report")}</span>
          <span class="sync-badge">同步正常</span>
        </div>
        <h3>历史维修案例</h3>
        <p>故障描述、处置过程、更换备件与最终验证结果。</p>
        <div class="source-stats">
          <span><strong>586</strong>条案例</span>
          <span><strong>92.4%</strong>已校验</span>
        </div>
      </article>
      <article class="source-card">
        <div class="source-card-top">
          <span class="source-type-icon">${icon("activity")}</span>
          <span class="sync-badge">实时接入</span>
        </div>
        <h3>设备实时数据</h3>
        <p>通过船端边缘节点接入传感器、报警与工况数据。</p>
        <div class="source-stats">
          <span><strong>68</strong>个测点</span>
          <span><strong>99.8%</strong>完整率</span>
        </div>
      </article>
    </div>
    <section class="source-table-wrap">
      <div class="source-table-head">
        <strong>最近导入内容</strong>
        <span class="source-status">自动同步已开启</span>
      </div>
      <table class="source-table">
        <thead><tr><th>文件名称</th><th>数据源</th><th>导入时间</th><th>处理状态</th><th>知识条目</th><th></th></tr></thead>
        <tbody>
          <tr>
            <td><div class="file-name"><span class="file-type">${icon("file")}</span><span><strong>MAN 6S50MC-C 维护手册</strong><small>MAN_ME_Manual_R12.pdf · 24.8 MB</small></span></div></td>
            <td>设备技术文档</td><td>2026-11-30 09:18</td><td><span class="source-status">已索引</span></td><td>186 条</td>
            <td><button class="table-action">${icon("more")}</button></td>
          </tr>
          <tr>
            <td><div class="file-name"><span class="file-type">${icon("file")}</span><span><strong>2026 年度主机故障记录</strong><small>ME_Fault_Cases_2026.xlsx · 2.1 MB</small></span></div></td>
            <td>历史维修案例</td><td>2026-11-29 16:40</td><td><span class="source-status">已索引</span></td><td>74 条</td>
            <td><button class="table-action">${icon("more")}</button></td>
          </tr>
          <tr>
            <td><div class="file-name"><span class="file-type">${icon("file")}</span><span><strong>舵机系统厂家技术通告</strong><small>Steering_Service_Letter_07.pdf · 3.6 MB</small></span></div></td>
            <td>设备技术文档</td><td>2026-11-27 11:06</td><td><span class="source-status">已索引</span></td><td>28 条</td>
            <td><button class="table-action">${icon("more")}</button></td>
          </tr>
        </tbody>
      </table>
    </section>`;
}

function renderSettings() {
  pageContent.innerHTML = `
    ${pageHead(
      "SYSTEM CONFIGURATION",
      "系统设置",
      "配置诊断模型、知识检索策略与安全策略，当前方案已同步至船端。",
      `<button class="button" data-action="check-updates">${icon("refresh")} 检查更新</button>
       <button class="button button-primary" data-action="save-settings">${icon("check")} 保存配置</button>`,
    )}
    <div class="settings-layout">
      <section class="settings-card">
        <div class="settings-section">
          <div class="settings-section-head">
            <strong>生成式大模型</strong>
            <p>默认使用本地 Qwen2.5-0.5B-Instruct 离线生成；填写兼容接口后优先使用远端模型。</p>
          </div>
          <div class="form-grid">
            <div class="form-group">
              <label for="llm-base-url">接口地址（Base URL）</label>
              <input id="llm-base-url" value="https://api.openai.com/v1" placeholder="https://api.openai.com/v1" />
            </div>
            <div class="form-group">
              <label for="llm-model">模型名称</label>
              <input id="llm-model" value="gpt-4o-mini" placeholder="gpt-4o-mini" />
            </div>
            <div class="form-group full">
              <label for="llm-api-key">API Key</label>
              <input id="llm-api-key" type="password" value="" placeholder="sk-..." autocomplete="off" />
            </div>
            <div class="form-group">
              <label for="model-temperature">推理温度</label>
              <input id="model-temperature" value="0.2" />
            </div>
          </div>
        </div>
        <div class="settings-section">
          <div class="settings-section-head">
            <strong>检索与数据源</strong>
            <p>切换知识检索引擎，并配置船端遥测数据接口。</p>
          </div>
          <div class="form-grid">
            <div class="form-group">
              <label for="retriever-select">检索引擎</label>
              <select id="retriever-select">
                <option value="semantic">语义向量（bge-small-zh）</option>
                <option value="tfidf">TF-IDF 向量</option>
                <option value="keyword">关键词匹配</option>
                <option value="qdrant">Qdrant（预留）</option>
              </select>
            </div>
            <div class="form-group">
              <label for="sensor-url">传感器数据接口</label>
              <input id="sensor-url" value="" placeholder="http://ship-edge:8080/api/telemetry" />
            </div>
            <div class="form-group">
              <label for="sensor-token">接入令牌（可选）</label>
              <input id="sensor-token" type="password" value="" placeholder="Bearer token，可留空" autocomplete="off" />
            </div>
            <div class="form-group">
              <label for="sensor-interval">拉取间隔（秒）</label>
              <input id="sensor-interval" type="number" min="1" value="10" />
            </div>
          </div>
        </div>
        <div class="settings-section">
          <div class="settings-section-head">
            <strong>检索策略</strong>
            <p>控制知识召回、答案严谨性与推理深度。</p>
          </div>
          <div class="toggle-row">
            <div class="toggle-copy"><strong>深度检索模式</strong><span>跨设备手册、历史案例与实时工况进行联合推理。</span></div>
            <label class="switch"><input id="deep-search-toggle" type="checkbox" checked /><span></span></label>
          </div>
          <div class="toggle-row">
            <div class="toggle-copy"><strong>显示答案来源</strong><span>在回答中展示知识条目、手册章节与数据来源。</span></div>
            <label class="switch"><input type="checkbox" checked /><span></span></label>
          </div>
          <div class="toggle-row">
            <div class="toggle-copy"><strong>高风险操作二次确认</strong><span>涉及拆检、旁通和安全阀调整时要求人工确认。</span></div>
            <label class="switch"><input type="checkbox" checked /><span></span></label>
          </div>
          <div class="toggle-row">
            <div class="toggle-copy"><strong>离线知识优先</strong><span>断网时仅使用已验证的船端知识库进行回答。</span></div>
            <label class="switch"><input type="checkbox" checked /><span></span></label>
          </div>
        </div>
        <div class="settings-section">
          <div class="settings-section-head">
            <strong>告警阈值</strong>
            <p>用于设备监测与诊断触发，修改后将同步至边缘节点。</p>
          </div>
          <div class="form-grid">
            <div class="form-group"><label for="pressure-threshold">滑油压力预警值（MPa）</label><input id="pressure-threshold" value="0.22" /></div>
            <div class="form-group"><label for="temp-threshold">排温偏差预警值（°C）</label><input id="temp-threshold" value="35" /></div>
          </div>
        </div>
      </section>
      <aside class="settings-card">
        <div class="system-health">
          <h3>系统健康度</h3>
          <div class="health-item">
            <div class="health-item-head"><span>诊断服务可用性</span><span>99.98%</span></div>
            <div class="health-track" style="--health-width:99.98%"><span></span></div>
          </div>
          <div class="health-item">
            <div class="health-item-head"><span>知识索引完整度</span><span>98.2%</span></div>
            <div class="health-track" style="--health-width:98.2%"><span></span></div>
          </div>
          <div class="health-item">
            <div class="health-item-head"><span>推理资源占用</span><span>64%</span></div>
            <div class="health-track" style="--health-width:64%"><span></span></div>
          </div>
        </div>
        <div class="node-card">
          <div class="node-card-head"><strong>船端边缘节点</strong><span>在线</span></div>
          <p>EDGE-YM2024-01<br>GPU 8.6 / 16 GB · 延迟 12 ms<br>知识版本 2026.11.30</p>
        </div>
        <div class="node-card">
          <div class="node-card-head"><strong>数据同步</strong><span>正常</span></div>
          <p>最近同步：2026-11-30 14:30<br>下次同步：预计 5 分钟后</p>
        </div>
      </aside>
    </div>`;
}

const GRAPH_ENTRIES = [
  { id: "KB-00184", title: "主机滑油压力持续偏低", equipment: "主机系统" },
  { id: "KB-00217", title: "主机排气温度异常升高", equipment: "主机系统" },
  { id: "KB-00306", title: "舵机液压压力波动", equipment: "舵机系统" },
  { id: "KB-00412", title: "海水冷却系统流量不足", equipment: "辅助系统" },
  { id: "KB-00538", title: "增压器异常振动与喘振", equipment: "增压系统" },
  { id: "KB-200010", title: "发电机定子绕组绝缘降低", equipment: "电气系统" },
];

const GRAPH_TYPE_META = {
  Equipment: { label: "设备系统", fill: "#f0f2f5", stroke: "#667085", text: "#333" },
  Component: { label: "零部件", fill: "#eef6ff", stroke: "#1e88e5", text: "#245b96" },
  FaultPhenomenon: { label: "故障现象", fill: "#eaf7f5", stroke: "#009688", text: "#006f65" },
  FaultCause: { label: "故障原因", fill: "#fff1ef", stroke: "#e65245", text: "#a83226" },
  RepairStep: { label: "维修步骤", fill: "#edf9f2", stroke: "#2e9d6b", text: "#1e754d" },
  Precaution: { label: "注意事项", fill: "#fff7e8", stroke: "#d98200", text: "#946000" },
};

const GRAPH_LINK_META = {
  CAUSES: { label: "导致", color: "#e65245", dash: "" },
  SOLUTION_FOR: { label: "解决方案", color: "#009688", dash: "" },
  OCCURS_ON: { label: "发生于", color: "#1e88e5", dash: "5 4" },
  HAS_COMPONENT: { label: "包含部件", color: "#98a2b3", dash: "3 4" },
  HAS_PRECAUTION: { label: "安全注意", color: "#d98200", dash: "2 4" },
};

function truncateGraphText(value, limit) {
  const text = String(value || "");
  return text.length > limit ? text.slice(0, limit) + "…" : text;
}

function buildGraphSvg(data) {
  const positions = {};
  const W = 920;
  const place = (node, x, y, w, h) => { positions[node.id] = { node, x, y, w, h }; };
  const byType = (type) => data.nodes.filter((node) => node.type === type);
  const causes = byType("FaultCause");
  const steps = byType("RepairStep");
  const components = byType("Component");
  const precautions = byType("Precaution");
  const equipment = byType("Equipment")[0];
  const phenomenon = byType("FaultPhenomenon")[0] || data.nodes.find((node) => node.id === data.focus);
  if (phenomenon) place(phenomenon, 350, 272, 220, 58);
  if (equipment) place(equipment, 375, 18, 170, 38);
  components.forEach((node, index) => {
    const w = 160; const gap = 55; const total = components.length * w + (components.length - 1) * gap;
    place(node, (W - total) / 2 + index * (w + gap), 92, w, 38);
  });
  causes.forEach((node, index) => { const offset = (causes.length - 1) * 93 / 2; place(node, 12, 272 - offset + index * 93, 210, 46); });
  steps.forEach((node, index) => { const offset = (steps.length - 1) * 102 / 2; place(node, 698, 301 - offset + index * 102, 210, 48); });
  precautions.forEach((node, index) => { const w = 250; const gap = 22; const total = precautions.length * w + (precautions.length - 1) * gap; place(node, (W - total) / 2 + index * (w + gap), 515, w, 46); });
  const edgeMarkup = data.links.map((link) => {
    const from = positions[link.source]; const to = positions[link.target]; if (!from || !to) return "";
    const fromCenter = { x: from.x + from.w / 2, y: from.y + from.h / 2 };
    const toCenter = { x: to.x + to.w / 2, y: to.y + to.h / 2 };
    const dx = to.x + to.w / 2 - fromCenter.x; const dy = to.y + to.h / 2 - fromCenter.y;
    const startX = fromCenter.x + dx * Math.min(from.w / 2 / Math.max(Math.abs(dx), 1), from.h / 2 / Math.max(Math.abs(dy), 1));
    const startY = fromCenter.y + dy * Math.min(from.w / 2 / Math.max(Math.abs(dx), 1), from.h / 2 / Math.max(Math.abs(dy), 1));
    const endX = toCenter.x - dx * Math.min(to.w / 2 / Math.max(Math.abs(dx), 1), to.h / 2 / Math.max(Math.abs(dy), 1));
    const endY = toCenter.y - dy * Math.min(to.w / 2 / Math.max(Math.abs(dx), 1), to.h / 2 / Math.max(Math.abs(dy), 1));
    const meta = GRAPH_LINK_META[link.relation] || { color: "#999", dash: "" };
    return `<line x1="${startX}" y1="${startY}" x2="${endX}" y2="${endY}" stroke="${meta.color}" stroke-width="1.5" stroke-dasharray="${meta.dash}" marker-end="url(#arrow-${link.relation})"><title>${escapeHtml(link.relation_name || meta.label)}</title></line>`;
  }).join("");
  const markers = Object.entries(GRAPH_LINK_META).map(([key, meta]) => `<marker id="arrow-${key}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="${meta.color}" /></marker>`).join("");
  const nodeMarkup = Object.values(positions).map(({ node, x, y, w, h }) => {
    const meta = GRAPH_TYPE_META[node.type] || GRAPH_TYPE_META.Component;
    const limit = node.type === "FaultPhenomenon" ? 15 : node.type === "Precaution" ? 19 : node.type === "RepairStep" ? 15 : 16;
    return `<g class="graph-node ${node.id === data.focus ? "focus" : ""}"><title>${escapeHtml(node.name)}</title><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="${meta.fill}" stroke="${meta.stroke}" stroke-width="${node.id === data.focus ? 2.2 : 1.2}" /><text x="${x + w / 2}" y="${y + h / 2 + 4.5}" text-anchor="middle" fill="${meta.text}" font-size="${node.type === "FaultPhenomenon" ? 13.5 : 12.5}" font-weight="${node.type === "FaultPhenomenon" ? 700 : 400}">${escapeHtml(truncateGraphText(node.name, limit))}</text></g>`;
  }).join("");
  return `<svg viewBox="0 0 ${W} 580" role="img" aria-label="故障原因、故障现象与维修步骤关系图"><defs>${markers}</defs><g class="graph-edges">${edgeMarkup}</g><g class="graph-nodes">${nodeMarkup}</g></svg>`;
}

async function loadGraphData() {
  const requestedEntry = state.graphEntry;
  state.graphLoading = true;
  state.graphError = "";
  try {
    const [statsResponse, graphResponse] = await Promise.all([
      fetch(`${API_BASE}/api/graph/stats`),
      fetch(`${API_BASE}/api/graph/subgraph/${encodeURIComponent(requestedEntry)}`),
    ]);
    if (!statsResponse.ok || !graphResponse.ok) throw new Error("graph service unavailable");
    const stats = await statsResponse.json(); const graph = await graphResponse.json();
    if (state.graphEntry !== requestedEntry) return;
    state.graphStats = stats; state.graphData = graph; state.graphError = "";
  } catch {
    if (state.graphEntry === requestedEntry) state.graphError = "图谱服务未连接，请确认完整版后端已启动。";
  } finally {
    state.graphLoading = false;
    if (state.page === "graph" && state.graphEntry === requestedEntry) renderGraph();
  }
}

function renderGraph() {
  if (state.page !== "graph") return;
  const entry = GRAPH_ENTRIES.find((item) => item.id === state.graphEntry) || GRAPH_ENTRIES[0];
  const stats = state.graphStats;
  const actions = `<button class="button" data-action="refresh-graph">${icon("refresh")} 刷新图谱</button>`;
  const options = GRAPH_ENTRIES.map((item) => `<option value="${item.id}" ${item.id === entry.id ? "selected" : ""}>${escapeHtml(item.equipment)} · ${escapeHtml(item.title)}</option>`).join("");
  const summary = `
    <div class="graph-summary">
      <div><span>实体总数</span><strong>${stats ? stats.entity_count.toLocaleString() : "--"}</strong><em>指标 ≥ 500</em></div>
      <div><span>关系总数</span><strong>${stats ? stats.relation_count.toLocaleString() : "--"}</strong><em>指标 ≥ 80</em></div>
      <div><span>故障现象</span><strong>${stats?.entity_types?.FaultPhenomenon ?? "--"}</strong><em>645 条知识对应现象</em></div>
      <div><span>关键装备</span><strong>${stats?.entity_types?.Equipment ?? "--"}</strong><em>含主机、液压、电气</em></div>
    </div>`;
  const selector = `
    <div class="graph-selector-bar">
      <label for="graph-entry-select">故障知识条目</label>
      <select id="graph-entry-select">${options}</select>
      <span>箭头方向表示：故障原因导致故障现象，维修步骤解决该故障现象。</span>
    </div>`;
  let workspace = "";
  if (state.graphError) {
    workspace = `<div class="graph-message graph-error"><strong>${escapeHtml(state.graphError)}</strong><button class="button button-primary" data-action="refresh-graph">${icon("refresh")} 重新加载</button></div>`;
  } else if (state.graphLoading || !state.graphData) {
    workspace = `<div class="graph-message"><strong>正在加载知识图谱…</strong><span>读取本体节点与关系数据</span></div>`;
  } else {
    const data = state.graphData;
    const nodesOf = (type) => data.nodes.filter((node) => node.type === type);
    const causes = nodesOf("FaultCause"); const steps = nodesOf("RepairStep"); const precautions = nodesOf("Precaution");
    const phenomenon = nodesOf("FaultPhenomenon")[0] || { name: entry.title };
    const legend = Object.entries(GRAPH_TYPE_META).map(([type, meta]) => `<span><i style="--node-color:${meta.stroke};--node-fill:${meta.fill}"></i>${meta.label}</span>`).join("");
    workspace = `
      <div class="graph-layout">
        <section class="graph-canvas-panel">
          <div class="graph-panel-head"><strong>${escapeHtml(phenomenon.name)}</strong><span>${data.nodes.length} 个实体 · ${data.links.length} 条关系</span></div>
          <div class="graph-svg-wrap">${buildGraphSvg(data)}</div>
          <div class="graph-legend">${legend}</div>
        </section>
        <aside class="graph-detail-panel">
          <div class="graph-panel-head"><strong>故障原因—解决方案</strong><span>${escapeHtml(entry.equipment)}</span></div>
          <div class="graph-detail-body">
            <div class="graph-detail-title"><span>当前故障现象</span><h3>${escapeHtml(phenomenon.name)}</h3><p>${escapeHtml(phenomenon.knowledge_id || "")} · ${escapeHtml(phenomenon.summary || "")}</p></div>
            <div class="graph-detail-section cause"><h4>可能原因</h4><ol>${causes.map((node) => `<li>${escapeHtml(node.name)}</li>`).join("")}</ol></div>
            <div class="graph-detail-section solution"><h4>对应维修步骤</h4><ol>${steps.map((node) => `<li>${escapeHtml(node.name)}</li>`).join("")}</ol></div>
            <div class="graph-detail-section caution"><h4>注意事项</h4><ul>${precautions.map((node) => `<li>${escapeHtml(node.name)}</li>`).join("")}</ul></div>
          </div>
        </aside>
      </div>`;
  }
  pageContent.innerHTML = `
    ${pageHead("KNOWLEDGE GRAPH", "知识图谱", "展示船舶故障知识中的设备、部件、故障原因、维修步骤与安全注意事项。", actions)}
    ${summary}${selector}${workspace}`;
  if (!state.graphLoading && !state.graphData && !state.graphError) loadGraphData();
}

function renderPage() {
  pageCrumb.textContent = pageMeta[state.page]?.label || "智能诊断";
  document.querySelectorAll(".nav-item").forEach((item) => {
    item.classList.toggle("active", item.dataset.page === state.page);
  });
  document.querySelectorAll(".work-tab").forEach((item) => {
    item.classList.toggle("active", item.dataset.page === state.page);
  });
  document.body.classList.remove("sidebar-open");
  switch (state.page) {
    case "knowledge":
      renderKnowledge();
      loadKnowledge();
      break;
    case "graph":
      renderGraph();
      break;
    case "monitoring":
      renderMonitoring();
      break;
    case "reports":
      renderReports();
      break;
    case "sources":
      renderSources();
      break;
    case "settings":
      renderSettings();
      loadSettingsForm();
      break;
    default:
      renderDiagnosis();
  }
  if (state.page === "monitoring") {
    startMonitoringPolling();
  } else {
    stopMonitoringPolling();
  }
  window.scrollTo({ top: 0, behavior: "auto" });
}

function navigate(page) {
  if (!pageMeta[page]) return;
  state.page = page;
  history.replaceState(null, "", `#${page}`);
  renderPage();
}

function findKnowledge(query) {
  const text = query.toLowerCase();
  const scoreEntry = (entry) => {
    let score = 0;
    const weighted = [
      [entry.title, 5],
      [entry.tags.join(" "), 4],
      [entry.equipment, 2],
      [entry.summary, 1],
    ];
    weighted.forEach(([words, weight]) => {
      String(words)
        .toLowerCase()
        .split(/[\s,，、]+/)
        .filter(Boolean)
        .forEach((word) => {
          if (word.length > 1 && text.includes(word)) score += weight;
        });
    });
    const keys = [
      ["滑油", "pressure"],
      ["压力", "pressure"],
      ["温度", "temperature"],
      ["排气", "temperature"],
      ["舵机", "steering"],
      ["液压", "steering"],
      ["冷却", "cooling"],
      ["海水", "cooling"],
      ["流量", "cooling"],
      ["增压", "turbocharger"],
      ["振动", "turbocharger"],
      ["喘振", "turbocharger"],
    ];
    const signals = keys.filter(([word]) => text.includes(word)).map(([, signal]) => signal);
    if (signals.includes("pressure") && signals.includes("temperature") && entry.id === "KB-00184") score += 8;
    if (signals.includes("temperature") && entry.id === "KB-00217") score += 8;
    if (signals.includes("steering") && signals.includes("pressure") && entry.id === "KB-00306") score += 9;
    if (signals.includes("cooling") && entry.id === "KB-00412") score += 9;
    if (signals.includes("turbocharger") && entry.id === "KB-00538") score += 9;
    return score;
  };
  const ranked = knowledgeEntries
    .map((entry) => ({ entry, score: scoreEntry(entry) }))
    .sort((a, b) => b.score - a.score);
  return ranked[0]?.score > 0 ? ranked[0].entry : null;
}

function buildAnswer(entry, query) {
  if (!entry) {
    return {
      title: "故障信息不足，需要补充设备工况",
      confidence: 58,
      intro: "我已理解你的问题，但目前可关联的设备和故障现象不足，暂时无法形成可靠的诊断结论。",
      assessment:
        "建议补充设备名称、当前工况、关键参数及报警出现时间。若已有报警代码或现场照片，也可以上传，以便缩小排查范围。",
      causes: [
        { label: "设备与工况信息缺失", percent: 46 },
        { label: "故障现象描述不完整", percent: 32 },
        { label: "实时数据尚未关联", percent: 22 },
      ],
      reason: "当前问题与知识库条目的语义匹配度低于诊断阈值，且未识别到可关联的实时设备参数。",
      actions: [
        "补充设备名称、型号和当前负荷。",
        "记录关键压力、温度、振动或流量参数。",
        "说明报警首次出现时间及是否伴随异常噪声。",
      ],
      sources: ["知识检索说明", "系统使用指南"],
    };
  }
  return {
    title: entry.title,
    confidence: 80,
    intro: `离线浏览器模式已匹配到知识条目 ${entry.id}。`,
    assessment: entry.summary,
    causes: entry.causes,
    reason: `典型表现：${entry.symptoms.join("、")}。当前为浏览器内置知识回退，未关联服务端实时工况。`,
    actions: entry.actions,
    sources: [`知识条目 ${entry.id}`, entry.source],
    model: "browser-fallback",
    model_provider: "template",
    retriever: "keyword",
  };
}

async function submitQuery(text) {
  const clean = String(text || "").trim();
  if (!clean || state.thinking) return;
  if (state.page !== "diagnosis") navigate("diagnosis");
  state.draft = "";
  state.chat.push({ role: "user", text: clean, time: "刚刚" });
  state.thinking = true;
  renderDiagnosis();

  let answer = null;
  let answerSource = "local";
  const controller = new AbortController();
  const abortTimer = window.setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(`${API_BASE}/api/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: clean, deep: state.deepSearch }),
      signal: controller.signal,
    });
    if (response.ok) {
      answer = await response.json();
      answerSource = "api";
    }
  } catch {
    answer = null;
  } finally {
    window.clearTimeout(abortTimer);
  }

  if (!answer) {
    const entry = findKnowledge(clean);
    answer = buildAnswer(entry, clean);
  }

  const finish = () => {
    state.thinking = false;
    state.chat.push({ role: "assistant", answer, time: "刚刚", source: answerSource });
    persistCurrentConversation();
    if (!document.getElementById("conversation")) {
      renderPage();
    } else {
      document.getElementById("welcome-card")?.classList.add("hidden");
      document.getElementById("conversation")?.classList.add("visible");
      renderChatThread();
    }
  };
  window.setTimeout(finish, answerSource === "api" ? 0 : 80);
}

async function pingBackend() {
  const status = document.getElementById("network-status");
  try {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 3000);
    const response = await fetch(`${API_BASE}/api/health`, { signal: controller.signal });
    window.clearTimeout(timer);
    if (!response.ok) throw new Error("unavailable");
    const data = await response.json();
    backend.online = true;
    backend.knowledgeCount = data.knowledge_count || 0;
    backend.graph = data.graph || null;
    if (status) {
      status.classList.add("online");
      status.querySelector("span").textContent = "诊断服务已连接";
    }
    loadMonitoring();
  } catch {
    backend.online = false;
    if (status) {
      status.classList.remove("online");
      status.querySelector("span").textContent = "离线模式 · 内置知识";
    }
  }
}

async function loadMonitoring() {
  if (!backend.online) return;
  try {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 4000);
    const response = await fetch(`${API_BASE}/api/monitoring`, { signal: controller.signal });
    window.clearTimeout(timer);
    if (!response.ok) return;
    const data = await response.json();
    const byId = Object.fromEntries(equipmentData.map((item) => [item.id, item]));
    state.monitoringData = (data.equipment || []).map((item) => ({
      ...item,
      statusText: item.status_text || item.status,
      spark: byId[item.id]?.spark || byId.main_engine?.spark,
    }));
    state.monitoringAlerts = data.alerts || state.monitoringAlerts;
    state.monitoringSource = data.source || "simulation";
    state.monitorRefreshedAt = data.refreshed_at || state.monitorRefreshedAt;
    if (state.page === "monitoring") renderMonitoring();
  } catch {
    /* 保持静态演示数据 */
  }
}

async function refreshMonitoringData() {
  try {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 5000);
    await fetch(`${API_BASE}/api/sensors/refresh`, { method: "POST", signal: controller.signal });
    window.clearTimeout(timer);
    await loadMonitoring();
    showToast("已拉取最新船端工况数据");
  } catch {
    showToast("数据刷新失败，已保留当前快照", "error");
  }
}

function startMonitoringPolling() {
  stopMonitoringPolling();
  monitoringPollTimer = window.setInterval(() => {
    if (state.page === "monitoring" && backend.online) loadMonitoring();
  }, 10000);
}

function stopMonitoringPolling() {
  if (monitoringPollTimer) {
    window.clearInterval(monitoringPollTimer);
    monitoringPollTimer = null;
  }
}

async function loadSettingsForm() {
  if (!backend.online) return;
  try {
    const response = await fetch(`${API_BASE}/api/settings`);
    if (!response.ok) return;
    const data = await response.json();
    setFieldValue("llm-base-url", data.llm_base_url || "");
    setFieldValue("llm-model", data.llm_model || "");
    setFieldValue("sensor-url", data.sensor_url || "");
    setFieldValue("sensor-token", data.sensor_token ? "" : "");
    setFieldValue("sensor-interval", String(data.sensor_interval ?? 10));
    const retriever = document.getElementById("retriever-select");
    if (retriever) retriever.value = data.retriever || "semantic";
    const deep = document.getElementById("deep-search-toggle");
    if (deep) deep.checked = Boolean(data.deep_search);
    const keyInput = document.getElementById("llm-api-key");
    if (keyInput && data.llm_api_key) {
      keyInput.placeholder = data.llm_api_key.startsWith("••") ? "已配置（留空保持不变）" : "已配置";
    }
    const sensorToken = document.getElementById("sensor-token");
    if (sensorToken && data.sensor_token) {
      sensorToken.placeholder = "已配置（留空保持不变）";
    }
  } catch {
    /* 设置页保持默认值 */
  }
}

function setFieldValue(id, value) {
  const element = document.getElementById(id);
  if (element) element.value = value;
}

async function saveSettingsForm() {
  const keyValue = document.getElementById("llm-api-key")?.value.trim() || "";
  const sensorTokenValue = document.getElementById("sensor-token")?.value.trim() || "";
  const payload = {
    llm_base_url: document.getElementById("llm-base-url")?.value.trim() || "",
    llm_model: document.getElementById("llm-model")?.value.trim() || "",
    sensor_url: document.getElementById("sensor-url")?.value.trim() || "",
    sensor_interval: Number(document.getElementById("sensor-interval")?.value || 10),
    retriever: document.getElementById("retriever-select")?.value || "semantic",
    deep_search: document.getElementById("deep-search-toggle")?.checked ?? true,
  };
  if (keyValue && !keyValue.startsWith("••")) payload.llm_api_key = keyValue;
  if (sensorTokenValue && !sensorTokenValue.startsWith("••")) payload.sensor_token = sensorTokenValue;

  try {
    const response = await fetch(`${API_BASE}/api/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) throw new Error("save failed");
    showToast("系统配置已保存，检索引擎已重建");
    await pingBackend();
    await loadSettingsForm();
  } catch {
    showToast("保存失败，请检查诊断服务是否在线", "error");
  }
}

function openModal(content) {
  modalRoot.innerHTML = `
    <div class="modal-backdrop" data-action="close-modal"></div>
    <section class="modal" role="dialog" aria-modal="true">${content}</section>`;
}

function closeModal() {
  modalRoot.innerHTML = "";
}

function notificationModal() {
  openModal(`
    <div class="modal-header">
      <div><h2>系统通知</h2><p>3 条未读信息 · 实时更新</p></div>
      <button class="modal-close" data-action="close-modal">${icon("close")}</button>
    </div>
    <div class="modal-body">
      <div class="alert-item" style="--alert-color:#e65a5a">
        <strong>主机滑油压力持续低于阈值</strong><p>ME-LUBE-01 已持续 12 分钟，建议立即执行智能诊断。</p>
        <span class="alert-time">${icon("clock")} 2 分钟前</span>
      </div>
      <div class="alert-item">
        <strong>海水冷却流量偏离基线</strong><p>较近 7 日基线下降 12.3%，已标记为待关注事件。</p>
        <span class="alert-time">${icon("clock")} 8 分钟前</span>
      </div>
      <div class="alert-item" style="--alert-color:#74a8d9">
        <strong>知识库同步完成</strong><p>新增 24 条知识，知识版本更新至 2026.11.30。</p>
        <span class="alert-time">${icon("clock")} 12 分钟前</span>
      </div>
    </div>
    <div class="modal-footer">
      <button class="button" data-action="close-modal">稍后处理</button>
      <button class="button button-primary" data-action="view-alerts">前往设备监测</button>
    </div>`);
}

function knowledgeDetail(entry) {
  modalRoot.innerHTML = `
    <div class="drawer-backdrop" data-action="close-modal"></div>
    <aside class="detail-drawer">
      <div class="drawer-head">
        <strong>知识条目详情</strong>
        <button class="modal-close" data-action="close-modal">${icon("close")}</button>
      </div>
      <div class="drawer-body">
        <div class="drawer-title-block">
          <span class="tag tag-teal">${escapeHtml(entry.equipment)}</span>
          <h2>${escapeHtml(entry.title)}</h2>
          <p>${entry.id} · ${entry.version} · 更新于 ${entry.updated}</p>
        </div>
        <div class="drawer-section">
          <h3>故障概述</h3>
          <p>${escapeHtml(entry.summary)}</p>
        </div>
        <div class="drawer-section">
          <h3>典型现象</h3>
          <div class="drawer-tags">${entry.symptoms.map((symptom) => `<span class="tag tag-amber">${escapeHtml(symptom)}</span>`).join("")}</div>
        </div>
        <div class="drawer-section">
          <h3>关联知识</h3>
          <div class="relation-row"><span>${escapeHtml(entry.relation[0])}</span><span class="relation-arrow">→</span><span>${escapeHtml(entry.relation[1])}</span></div>
          <div class="relation-row"><span>${escapeHtml(entry.relation[1])}</span><span class="relation-arrow">→</span><span>${escapeHtml(entry.relation[2])}</span></div>
          <div class="relation-row"><span>${escapeHtml(entry.relation[2])}</span><span class="relation-arrow">→</span><span>${escapeHtml(entry.relation[3])}</span></div>
        </div>
        <div class="drawer-section">
          <h3>建议排查步骤</h3>
          <div class="check-list">
            ${entry.actions.map((action) => `<div class="check-item"><span class="fake-check">${icon("check")}</span><span class="check-copy">${escapeHtml(action)}</span></div>`).join("")}
          </div>
        </div>
        <div class="drawer-section">
          <h3>知识标签</h3>
          <div class="drawer-tags">${entry.tags.map((tag) => `<span class="tag tag-gray">${escapeHtml(tag)}</span>`).join("")}</div>
        </div>
        <div class="drawer-section">
          <button class="button button-primary" data-action="ask-knowledge" data-title="${escapeHtml(entry.title)}">${icon("search")} 由此知识发起诊断</button>
        </div>
      </div>
    </aside>`;
}

function newReportModal() {
  openModal(`
    <form id="new-report-form">
      <div class="modal-header">
        <div><h2>新建诊断报告</h2><p>填写基础信息，报告保存后可继续补充诊断结论。</p></div>
        <button class="modal-close" type="button" data-action="close-modal">${icon("close")}</button>
      </div>
      <div class="modal-body">
        <div class="report-form-grid">
          <div class="full"><label class="form-label" for="report-title">报告名称</label><input id="report-title" required placeholder="例如：主机滑油压力异常诊断报告" /></div>
          <div><label class="form-label" for="report-equipment">设备系统</label><select id="report-equipment"><option>主机系统</option><option>舵机系统</option><option>辅助系统</option><option>增压系统</option></select></div>
          <div><label class="form-label" for="report-owner">负责人</label><input id="report-owner" value="陈海川" /></div>
          <div class="full"><label class="form-label" for="report-summary">故障描述</label><textarea id="report-summary" required placeholder="简要描述故障现象、当前工况与已采取措施"></textarea></div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="button" type="button" data-action="close-modal">取消</button>
        <button class="button button-primary" type="submit">${icon("plus")} 创建报告</button>
      </div>
    </form>`);
}

function importKnowledgeModal() {
  openModal(`
    <div class="modal-header">
      <div><h2>导入知识</h2><p>支持 PDF、Word、TXT 与 CSV，单文件最大 50 MB。</p></div>
      <button class="modal-close" data-action="close-modal">${icon("close")}</button>
    </div>
    <div class="modal-body">
      <button class="upload-zone" style="width:100%;border-width:1px" data-action="choose-file">
        <span>
          <span class="upload-icon">${icon("file")}</span>
          <strong>点击选择文件，或拖拽到这里</strong>
          <span>系统将自动提取实体、关系与故障处置知识</span>
        </span>
      </button>
    </div>
    <div class="modal-footer">
      <button class="button" data-action="close-modal">取消</button>
      <button class="button button-primary" data-action="mock-import">${icon("database")} 开始解析</button>
    </div>`);
}

function previewReport(report) {
  state.selectedReport = report.id;
  openModal(`
    <div class="modal-header">
      <div><h2>诊断报告预览</h2><p>${report.id} · 已通过轮机长复核</p></div>
      <button class="modal-close" data-action="close-modal">${icon("close")}</button>
    </div>
    <div class="modal-body">
      <div class="preview-cover" style="border-radius:12px;margin-bottom:16px">
        <small>SHIP DIAGNOSIS REPORT</small>
        <strong>${escapeHtml(report.title)}</strong>
        <span>${report.ship} · ${report.date}</span>
      </div>
      <div class="preview-meta-grid">
        <div class="preview-meta"><span>设备系统</span><strong>${escapeHtml(report.equipment)}</strong></div>
        <div class="preview-meta"><span>诊断置信度</span><strong>${report.confidence}</strong></div>
        <div class="preview-meta"><span>负责人</span><strong>${escapeHtml(report.owner)}</strong></div>
        <div class="preview-meta"><span>状态</span><strong>${report.statusText}</strong></div>
      </div>
      <div class="preview-summary">
        <strong>诊断摘要</strong>
        <p>${escapeHtml(report.summary)}</p>
      </div>
      <div class="safety-note">${icon("shield")} 处置前请确认安全隔离措施、备用设备状态及人员职责。</div>
    </div>
    <div class="modal-footer">
      <button class="button" data-action="close-modal">关闭</button>
      <button class="button button-primary" data-action="download-report">${icon("download")} 下载报告</button>
    </div>`);
}

function createWorkOrder() {
  const id = `RPT-2026-${String(Date.now()).slice(-6)}`;
  state.reports.unshift({
    id,
    title: "主机滑油压力异常维修工单",
    ship: "“远海”轮",
    equipment: "主机系统",
    status: "process",
    statusText: "跟进中",
    date: "2026-11-30 14:32",
    owner: "陈海川",
    confidence: "92%",
    summary:
      "依据智能诊断建议创建。优先切换备用滑油泵并检查吸油滤器压差，随后核验调压阀与轴瓦间隙，完成后记录滑油压力恢复情况。",
  });
  state.selectedReport = id;
  saveReports();
  showToast("维修工单已生成，可在诊断报告中继续跟进");
}


function persistCurrentConversation() {
  if (!state.chat.length) return;
  const now = new Date().toISOString();
  const firstQuestion = state.chat.find((message) => message.role === "user")?.text || "未命名对话";
  const title = firstQuestion.length > 26 ? firstQuestion.slice(0, 26) + "…" : firstQuestion;
  const messages = JSON.parse(JSON.stringify(state.chat));
  const existing = state.conversations.find((item) => item.id === state.activeConversationId);
  if (existing) { existing.title = title; existing.messages = messages; existing.updatedAt = now; }
  else {
    state.activeConversationId = `conv-${Date.now()}-${Math.random().toString(16).slice(2, 7)}`;
    state.conversations.unshift({ id: state.activeConversationId, title, createdAt: now, updatedAt: now, messages });
  }
  state.conversations.sort((a, b) => String(b.updatedAt).localeCompare(String(a.updatedAt)));
  state.conversations = state.conversations.slice(0, 50);
  saveConversationHistory();
}

function startNewConversation() {
  if (state.thinking) { showToast("当前问题正在处理中，请稍候", "error"); return; }
  state.chat = []; state.activeConversationId = null; state.draft = ""; state.thinking = false;
  renderDiagnosis();
  window.scrollTo({ top: 0, behavior: "auto" });
}

function loadConversation(id) {
  const conversation = state.conversations.find((item) => item.id === id);
  if (!conversation) return;
  state.chat = JSON.parse(JSON.stringify(conversation.messages));
  state.activeConversationId = conversation.id; state.draft = ""; state.thinking = false;
  closeModal(); renderDiagnosis();
  window.setTimeout(() => window.scrollTo({ top: document.body.scrollHeight, behavior: "auto" }), 0);
}

function deleteConversation(id) {
  state.conversations = state.conversations.filter((item) => item.id !== id);
  if (state.activeConversationId === id) { state.chat = []; state.activeConversationId = null; renderDiagnosis(); }
  saveConversationHistory();
  if (state.conversations.length) historyConversationsModal(); else closeModal();
  showToast("历史对话已删除");
}

function formatConversationTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (number) => String(number).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function historyConversationsModal() {
  const items = [...state.conversations].sort((a, b) => String(b.updatedAt).localeCompare(String(a.updatedAt))).map((conversation) => {
    const assistantCount = conversation.messages.filter((message) => message.role === "assistant").length;
    const lastAnswer = [...conversation.messages].reverse().find((message) => message.role === "assistant")?.answer;
    return `
      <div class="history-item ${conversation.id === state.activeConversationId ? "active" : ""}">
        <button class="history-open" type="button" data-action="load-conversation" data-conversation-id="${escapeHtml(conversation.id)}">
          <strong>${escapeHtml(conversation.title)}</strong>
          <span>${formatConversationTime(conversation.updatedAt)} · ${assistantCount} 轮问答${lastAnswer?.title ? ` · ${escapeHtml(lastAnswer.title)}` : ""}</span>
        </button>
        <button class="table-action history-delete" type="button" data-action="delete-conversation" data-conversation-id="${escapeHtml(conversation.id)}" aria-label="删除历史对话">${icon("close")}</button>
      </div>`;
  }).join("");
  openModal(`
    <div class="modal-header">
      <div><h2>历史对话</h2><p>对话保存在当前浏览器中，最多保留最近 50 组。</p></div>
      <button class="modal-close" type="button" data-action="close-modal">${icon("close")}</button>
    </div>
    <div class="modal-body">${items ? `<div class="history-list">${items}</div>` : `<div class="history-empty">暂无历史对话。提交一次故障问题后，会自动保存在这里。</div>`}</div>
    <div class="modal-footer"><button class="button" type="button" data-action="close-modal">关闭</button><button class="button button-primary" type="button" data-action="new-conversation">新建对话</button></div>`);
}

function exportLatestAnswer() {
  let answerIndex = -1;
  for (let index = state.chat.length - 1; index >= 0; index -= 1) {
    if (state.chat[index].role === "assistant") { answerIndex = index; break; }
  }
  if (answerIndex < 0) { showToast("当前对话还没有可导出的诊断答案", "error"); return; }
  const answer = state.chat[answerIndex].answer || {};
  const question = [...state.chat.slice(0, answerIndex)].reverse().find((message) => message.role === "user")?.text || "";
  const lines = [
    "# 船擎智检诊断答案", "",
    `- 导出时间：${new Date().toLocaleString("zh-CN", { hour12: false })}`,
    `- 诊断条目：${answer.matched_id || "未匹配"}`,
    `- 检索方式：${answer.retriever || "知识库检索"}`,
    `- 生成模型：${answer.model || "模板回退"}`, "",
    "## 问题", "", question, "",
    "## 诊断结论", "", `**${answer.title || "诊断结果"}**`, "", answer.assessment || "", "",
    "## 可能原因", "",
    ...(answer.causes || []).map((cause, index) => `${index + 1}. ${cause.label}${cause.percent != null ? `（参考权重 ${cause.percent}%）` : ""}`), "",
    "## 建议处置步骤", "",
    ...(answer.actions || []).map((action, index) => `${index + 1}. ${action}`), "",
    "## 判断依据", "", answer.reason || "", "",
    "## 参考来源", "",
    ...(answer.sources || []).map((source) => `- ${source}`), "",
    "## 检索证据", "",
    ...(answer.retrieved || []).map((item, index) => `${index + 1}. ${item.id} ${item.title}（融合分 ${item.score}）`), "",
    "> 本答案由检索知识生成，仅用于辅助诊断。涉及拆检、带电作业和重要操作时，请由具备资质的船员按规程确认。", "",
  ];
  const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  const now = new Date();
  const pad = (number) => String(number).padStart(2, "0");
  link.href = url;
  link.download = `船擎智检_诊断答案_${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}_${pad(now.getHours())}${pad(now.getMinutes())}.md`;
  document.body.appendChild(link); link.click(); link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  showToast("诊断答案已导出为 Markdown 文档");
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
  showToast("诊断建议已复制");
}

document.addEventListener("click", (event) => {
  const nav = event.target.closest(".nav-item[data-page]");
  if (nav) {
    navigate(nav.dataset.page);
    return;
  }

  const workTab = event.target.closest(".work-tab[data-page]");
  if (workTab) {
    navigate(workTab.dataset.page);
    return;
  }

  const suggestion = event.target.closest("[data-suggest]");
  if (suggestion) {
    submitQuery(suggestion.dataset.suggest);
    return;
  }

  const knowledgeRow = event.target.closest("[data-knowledge-id]");
  if (knowledgeRow) {
    const entry = state.knowledgeItems.find((item) => item.id === knowledgeRow.dataset.knowledgeId);
    if (entry) knowledgeDetail(entry);
    return;
  }

  const filter = event.target.closest("[data-knowledge-filter]");
  if (filter) {
    state.knowledgeFilter = filter.dataset.knowledgeFilter;
    state.knowledgePage = 1;
    loadKnowledge();
    return;
  }

  const knowledgePageButton = event.target.closest("[data-knowledge-page]");
  if (knowledgePageButton && !knowledgePageButton.disabled) {
    state.knowledgePage = Number(knowledgePageButton.dataset.knowledgePage);
    loadKnowledge();
    return;
  }

  const equipment = event.target.closest("[data-equipment]");
  if (equipment) {
    state.selectedEquipment = equipment.dataset.equipment;
    renderMonitoring();
    return;
  }

  const chartTab = event.target.closest("[data-chart-metric]");
  if (chartTab) {
    state.chartMetric = chartTab.dataset.chartMetric;
    renderMonitoring();
    return;
  }

  if (event.target.closest("[data-report-status]")) return;

  const reportRow = event.target.closest("[data-report-id]");
  if (reportRow) {
    state.selectedReport = reportRow.dataset.reportId;
    renderReports();
    return;
  }

  const actionEl = event.target.closest("[data-action]");
  if (!actionEl) return;
  const action = actionEl.dataset.action;

  switch (action) {
    case "toggle-deep":
      state.deepSearch = !state.deepSearch;
      actionEl.classList.toggle("active", state.deepSearch);
      showToast(state.deepSearch ? "已开启深度检索" : "已切换至快速检索");
      break;
    case "attach":
      document.getElementById("file-input").click();
      break;
    case "voice":
      showToast("语音输入已就绪，请直接说出故障现象");
      break;
    case "new-conversation":
      closeModal();
      startNewConversation();
      break;
    case "history-conversations":
      historyConversationsModal();
      break;
    case "export-answer":
      exportLatestAnswer();
      break;
    case "load-conversation":
      loadConversation(actionEl.dataset.conversationId);
      break;
    case "delete-conversation":
      deleteConversation(actionEl.dataset.conversationId);
      break;
    case "refresh-graph":
      state.graphData = null;
      renderGraph();
      break;
    case "generate-order":
      createWorkOrder();
      break;
    case "copy-answer": {
      const latest = state.chat.at(-1);
      copyText(latest?.answer ? `${latest.answer.title}\n${latest.answer.assessment}` : "诊断建议");
      break;
    }
    case "follow-up":
      document.getElementById("composer-input")?.focus();
      break;
    case "feedback-good":
    case "feedback-bad":
      actionEl.style.color = action === "feedback-good" ? "var(--green-600)" : "var(--amber-600)";
      showToast("感谢反馈，已记录本次回答质量");
      break;
    case "import-knowledge":
      importKnowledgeModal();
      break;
    case "choose-file":
      document.getElementById("file-input").click();
      break;
    case "mock-import":
      closeModal();
      showToast("已创建解析任务，预计 15 秒内完成");
      break;
    case "export-knowledge":
      showToast("知识目录已导出");
      break;
    case "filter-info":
    case "report-filter":
      showToast("高级筛选条件将在下个版本开放");
      break;
    case "refresh-monitoring": {
      refreshMonitoringData();
      break;
    }
    case "diagnose-alert":
      submitQuery("主机滑油压力持续偏低，伴随滑油温度升高，可能是什么原因？");
      break;
    case "export-monitoring":
      showToast("近 24 小时设备监测数据已导出");
      break;
    case "new-report":
      newReportModal();
      break;
    case "preview-report": {
      const report = state.reports.find((item) => item.id === state.selectedReport);
      if (report) previewReport(report);
      break;
    }
    case "download-report":
      showToast("诊断报告已生成 PDF");
      break;
    case "export-reports":
      showToast("已导出全部诊断报告");
      break;
    case "sync-all":
      showToast("所有数据源同步任务已提交");
      break;
    case "add-source":
      importKnowledgeModal();
      break;
    case "save-settings":
      saveSettingsForm();
      break;
    case "check-updates":
      showToast("当前已是最新版本");
      break;
    case "close-modal":
      closeModal();
      break;
    case "view-alerts":
      closeModal();
      navigate("monitoring");
      break;
    case "ask-knowledge":
      closeModal();
      submitQuery(`${actionEl.dataset.title}，请给出故障原因和排查建议`);
      break;
    case "notification":
      notificationModal();
      break;
    case "user-profile":
      openModal(`
        <div class="modal-header"><div><h2>陈海川</h2><p>轮机长 · 高级权限 · “远海”轮</p></div><button class="modal-close" data-action="close-modal">${icon("close")}</button></div>
        <div class="modal-body">
          <div class="system-health" style="padding:0">
            <div class="toggle-row"><div class="toggle-copy"><strong>账号状态</strong><span>已通过企业身份验证</span></div><span class="status-badge status-done">正常</span></div>
            <div class="toggle-row"><div class="toggle-copy"><strong>本次登录</strong><span>2026-11-30 08:12 · 船端安全终端</span></div><span class="tag tag-teal">已验证</span></div>
            <div class="toggle-row"><div class="toggle-copy"><strong>诊断权限</strong><span>可执行高风险诊断与报告归档</span></div><span class="tag tag-blue">高级</span></div>
          </div>
        </div>
        <div class="modal-footer"><button class="button" data-action="close-modal">关闭</button><button class="button button-primary" data-action="save-settings">保存</button></div>`);
      break;
  }
});

document.addEventListener("submit", (event) => {
  if (event.target.id === "composer-form") {
    event.preventDefault();
    submitQuery(state.draft);
    return;
  }
  if (event.target.id === "new-report-form") {
    event.preventDefault();
    const form = new FormData(event.target);
    const title = document.getElementById("report-title").value.trim();
    const equipment = document.getElementById("report-equipment").value;
    const owner = document.getElementById("report-owner").value.trim() || "陈海川";
    const summary = document.getElementById("report-summary").value.trim();
    if (!title || !summary) return;
    const id = `RPT-2026-${String(Date.now()).slice(-6)}`;
    state.reports.unshift({
      id,
      title,
      ship: "“远海”轮",
      equipment,
      status: "draft",
      statusText: "草稿",
      date: "2026-11-30 14:32",
      owner,
      confidence: "—",
      summary,
    });
    state.selectedReport = id;
    saveReports();
    closeModal();
    renderReports();
    showToast("诊断报告已创建");
  }
});

document.addEventListener("input", (event) => {
  if (event.target.id === "composer-input") {
    state.draft = event.target.value;
    event.target.style.height = "auto";
    event.target.style.height = `${Math.min(event.target.scrollHeight, 132)}px`;
    const button = document.querySelector(".send-button");
    if (button) button.disabled = !state.draft.trim() || state.thinking;
  }
  if (event.target.id === "knowledge-search") {
    state.knowledgeSearch = event.target.value;
    state.knowledgePage = 1;
    window.clearTimeout(knowledgeDebounceTimer);
    knowledgeDebounceTimer = window.setTimeout(() => loadKnowledge(), 180);
  }
});

document.addEventListener("change", (event) => {
  if (event.target.matches("[data-report-status]")) {
    updateReportStatus(event.target.dataset.reportStatus, event.target.value);
    return;
  }
  if (event.target.id === "graph-entry-select") {
    state.graphEntry = event.target.value;
    state.graphData = null;
    state.graphStats = null;
    state.graphError = "";
    renderGraph();
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeModal();
  if (event.target.id === "composer-input" && event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    submitQuery(state.draft);
  }
});

document.getElementById("notification-button").addEventListener("click", notificationModal);
document.getElementById("menu-button").addEventListener("click", () => {
  if (window.matchMedia("(max-width: 1024px)").matches) {
    document.body.classList.toggle("sidebar-open");
  } else {
    document.body.classList.toggle("sidebar-collapsed");
  }
});
document.getElementById("sidebar-scrim").addEventListener("click", () => document.body.classList.remove("sidebar-open"));
document.getElementById("file-input").addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  if (!file) return;
  closeModal();
  showToast(`已添加 ${file.name}，开始解析设备文档`);
  event.target.value = "";
});

window.addEventListener("hashchange", () => {
  const page = location.hash.slice(1);
  if (pageMeta[page] && page !== state.page) {
    state.page = page;
    renderPage();
  }
});

const initialPage = location.hash.slice(1);
if (pageMeta[initialPage]) state.page = initialPage;
renderPage();

function updateTopbarClock() {
  const now = new Date();
  const date = document.getElementById("topbar-date");
  const time = document.getElementById("topbar-time");
  if (date) date.textContent = now.toLocaleDateString("zh-CN", { year: "numeric", month: "2-digit", day: "2-digit", weekday: "short" });
  if (time) time.textContent = now.toLocaleTimeString("zh-CN", { hour12: false });
}
updateTopbarClock();
window.setInterval(updateTopbarClock, 1000);

const sharedQuery = new URLSearchParams(location.search).get("query");
if (sharedQuery) {
  window.setTimeout(() => submitQuery(sharedQuery), 80);
}

pingBackend();
