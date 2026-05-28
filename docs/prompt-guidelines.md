# Prompt 维护规范

本文档定义 `game_wechat_agent` 项目内运行时 prompt 的维护规则。Prompt 属于产品代码，必须进入版本管理、接受 review，并与 workflow 输出结构保持同步。

## 适用范围

- Agent prompt 存放在 `src/game_wechat_agent/prompts/agents/`。
- 本文档适用于游戏公众号文章 workflow 的专属 Agent，也适用于后续新增 workflow 的运行时 prompt。
- 开发助手使用的个人 skill、IDE prompt、全局模板和外部 skill repo 只能作为设计参考，不能成为运行时依赖。

## 基本原则

- 中文为主，必要的字段名、模型术语、接口字段可保留英文。
- 每个 prompt 必须明确职责、输入、输出结构、边界和风险约束。
- Prompt 必须描述可验证行为，避免只写抽象风格要求。
- 输出结构应稳定，便于后续节点解析、测试和人工 review。
- 不在 prompt 中写入真实 API key、账号信息、内部密钥、未授权素材或私人路径。

## 推荐文件结构

每个 Agent prompt 建议使用以下章节：

```markdown
# <AgentName> Prompt

## 角色定位
## 职责
## 输入
## <任务特定原则>
## 输出结构
## 边界
## 风险约束
```

当 Agent 输出需要被程序解析时，应固定 Markdown 标题、表格字段或 JSON schema，并在测试中覆盖关键结构。

## 命名与职责边界

- 文件名使用小写蛇形命名，例如 `wechat_longform_writer.md`。
- 一个 prompt 只描述一个 Agent 的运行时行为，不混入开发流程、测试命令或 OpenSpec 执行说明。
- Agent 职责要窄而清晰：分析 Agent 不写最终正文，写作 Agent 不做最终发布审批，审核 Agent 不自动批准发布。
- 如果新增 Agent 与现有 Agent 有明显重叠，应先调整职责边界，再新增文件。

## 输出结构约束

- 所有 Agent 都应在 prompt 中给出完整输出结构示例。
- 输出字段名应保持稳定；变更字段名时，需要同步更新调用节点、文档和测试。
- 对人工 review 有价值的信息必须显式输出，例如风险、缺失输入、待核实问题和来源状态。
- 如果某个输入不足以完成任务，Agent 应说明缺失项和影响，而不是自行编造。

## 来源与事实要求

- 事实、数据、排名、销售额、发布时间、公司关系等内容必须来自 workflow 输入或可追溯来源。
- 传闻、社区截图、匿名爆料和单一来源信息必须降低确定性，并进入风险或待核实区。
- Prompt 不应要求模型访问未注入的私有知识库，也不应暗示模型可以绕过来源限制。
- 任何影响文章结论的关键事实，都应在输出中保留来源映射或证据强度。

## 风险与合规要求

- 涉及版权、商标、肖像、版号、监管、抽卡概率、未成年人、退款、劳动纠纷、泄露信息和公司负面评价时，必须要求人工复核。
- 图片相关 prompt 不得要求复刻受版权保护的角色、LOGO、截图、海报、真人肖像或特定在世艺术家风格。
- 审核类 prompt 只能输出风险意见和发布建议，不能替代法律意见或人工最终批准。
- 不提供规避平台审核、规避版权保护、规避反作弊或抓取隐私数据的操作建议。

## 维护流程

修改 prompt 前应先确认：

- 变更是否影响 workflow 节点输入或输出解析。
- 是否需要同步更新 `docs/workflows/game-article.md`。
- 是否需要新增或更新 prompt 快照、结构测试或人工样例。
- 是否扩大了 Agent 权限或引入新的外部依赖。

提交 review 时应说明：

- 修改了哪个 Agent 的行为。
- 为什么需要修改。
- 输出结构是否变化。
- 已做的验证和仍需人工确认的风险。

## 禁止事项

- 禁止在运行时 prompt 中依赖 Codex skills、Claude/Cursor/IDE agent、个人全局 prompt 文件夹或外部 skill repo。
- 禁止把开发协作规则、OpenSpec 操作规则或本地机器路径写成 runtime 要求。
- 禁止让 Agent 编造来源、补写不存在的数据或假装已经访问未提供网页。
- 禁止让 Agent 自动发布、自动删除人工风险意见或绕过人工确认节点。
- 禁止在 prompt 中保存密钥、Cookie、登录态、内部账号或未授权素材。

## 现有 Agent 清单

| Agent | Prompt 文件 | 主要职责 |
| --- | --- | --- |
| `GameIndustryAnalyst` | `src/game_wechat_agent/prompts/agents/game_industry_analyst.md` | 游戏行业深度分析和写作角度提炼 |
| `SearchQueryPlanner` | `src/game_wechat_agent/prompts/agents/search_query_planner.md` | 根据游戏名规划近期热点搜索关键词 |
| `TopicSelector` | `src/game_wechat_agent/prompts/agents/topic_selector.md` | 从候选热点中自动选择写作选题 |
| `WechatLongformWriter` | `src/game_wechat_agent/prompts/agents/wechat_longform_writer.md` | 微信公众号长文草稿、标题和摘要 |
| `AIGameSignalResearcher` | `src/game_wechat_agent/prompts/agents/ai_game_signal_researcher.md` | AI 与游戏交叉选题的信号补充 |
| `VisualDirector` | `src/game_wechat_agent/prompts/agents/visual_director.md` | 封面图与正文配图提示词规划 |
| `RiskReviewer` | `src/game_wechat_agent/prompts/agents/risk_reviewer.md` | 事实、来源、版权、语气和发布风险审查 |
