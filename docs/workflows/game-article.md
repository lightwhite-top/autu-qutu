# 游戏公众号文章 Workflow

本文档描述 `game_wechat_agent` 的首个 LangGraph workflow：游戏行业微信公众号文章生成。该 workflow 的目标是从热点发现开始，经人工选题确认、研究、分析、写作、视觉规划和风险审查，产出可交给人工最终 review 的文章包。

运行时行为应只依赖本仓库代码、配置和 `src/game_wechat_agent/prompts/agents/` 下的项目内 prompt，不依赖 Codex skills、外部 skill repo、个人 prompt 目录或 IDE 专属能力。

## 目标

- 发现浏览器或搜索来源中的游戏行业热点。
- 对热点进行标准化、去重、聚类和可解释评分。
- 在写作前由人工选择选题。
- 针对游戏行业主题生成研究材料、分析结论、公众号长文草稿和视觉提示词。
- 在任何发布或导出动作前进行风险审查和人工最终确认。

## 输入

建议 workflow 入口状态包含：

- `account_profile`: 公众号定位、读者画像、栏目偏好、语气和禁区。
- `source_config`: 热点来源配置、采集范围、时间窗口和优先级。
- `run_goal`: 本次运行目标，例如日更选题、深度长文、事件复盘或专题策划。
- `article_constraints`: 字数、截止时间、图片数量、是否需要 AI-game enrichment 等限制。
- `provider_profile`: screening、reasoning、writing、review、image_prompting 等模型 profile 名称。
- `human_controls`: 人工审批人、暂停策略、取消策略和最终确认要求。

所有密钥和模型供应商参数应来自环境变量或 `.env`，不应写入 workflow 文档或 prompt。

## 输出文章包

最终输出应包含：

- `selected_topic`: 人工确认的选题。
- `score_breakdown`: 选题评分明细。
- `title_candidates`: 标题候选。
- `recommended_title`: 推荐标题。
- `article_summary`: 文章摘要。
- `markdown_draft`: Markdown 正文草稿。
- `cover_image_prompt`: 封面图提示词和负面提示词。
- `inline_image_prompts`: 正文配图提示词列表。
- `source_list`: 来源 URL、标题、来源、发布时间或抓取时间。
- `review_findings`: 审核结论、必须修改项、建议修改项和残余风险。
- `human_review_status`: 人工最终 review 状态。

## 节点流程

推荐 LangGraph 结构如下：

```text
START
  -> load_account_profile
  -> collect_game_hotspots
  -> normalize_and_cluster_topics
  -> score_candidate_topics
  -> human_select_topic
  -> research_selected_topic
  -> route_analysis_depth
  -> game_industry_analyst / quick_context
  -> ai_game_signal_researcher (conditional)
  -> plan_article_outline
  -> wechat_longform_writer
  -> visual_director
  -> risk_reviewer
  -> human_final_review
  -> END
```

## 节点职责

| 节点 | 职责 | 关键输出 |
| --- | --- | --- |
| `load_account_profile` | 加载账号定位、读者画像、语气和禁区 | `account_profile` |
| `collect_game_hotspots` | 从配置来源收集热点记录 | `hotspot_records` |
| `normalize_and_cluster_topics` | 标准化、去重并聚类相近热点 | `topic_clusters` |
| `score_candidate_topics` | 生成可解释评分和排序 | `candidate_topics` |
| `human_select_topic` | 暂停并等待人工选择或取消 | `selected_topic` |
| `research_selected_topic` | 补充事实、时间线、数据和来源 | `research_notes`, `source_list` |
| `route_analysis_depth` | 判断走深度分析、轻量上下文或 AI-game enrichment | `analysis_route` |
| `game_industry_analyst` | 输出行业深度分析和写作角度 | `analysis_brief` |
| `ai_game_signal_researcher` | 在 AI 与游戏强相关时补充技术和产品信号 | `ai_game_brief` |
| `plan_article_outline` | 汇总研究与分析，形成写作输入 | `writing_brief` |
| `wechat_longform_writer` | 生成标题、摘要、正文草稿和来源映射 | `article_draft` |
| `visual_director` | 生成封面和正文配图方案 | `image_plan` |
| `risk_reviewer` | 审查事实、来源、版权、语气和发布风险 | `review_findings` |
| `human_final_review` | 暂停并等待人工最终确认 | `human_review_status` |

## Agent Prompt 映射

| Agent | 使用节点 | Prompt 文件 |
| --- | --- | --- |
| `GameIndustryAnalyst` | `game_industry_analyst` | `src/game_wechat_agent/prompts/agents/game_industry_analyst.md` |
| `WechatLongformWriter` | `wechat_longform_writer` | `src/game_wechat_agent/prompts/agents/wechat_longform_writer.md` |
| `AIGameSignalResearcher` | `ai_game_signal_researcher` | `src/game_wechat_agent/prompts/agents/ai_game_signal_researcher.md` |
| `VisualDirector` | `visual_director` | `src/game_wechat_agent/prompts/agents/visual_director.md` |
| `RiskReviewer` | `risk_reviewer` | `src/game_wechat_agent/prompts/agents/risk_reviewer.md` |

## 选题评分

初版评分应保持可解释，建议包含：

- `player_discussion_heat`: 玩家讨论热度。
- `industry_value`: 行业价值和长期解释空间。
- `account_fit`: 与账号定位和读者兴趣的匹配度。
- `opinion_potential`: 是否有清晰观点和讨论张力。
- `evidence_availability`: 可验证材料是否充足。
- `timeliness`: 时效性。
- `risk_score`: 法务、版权、舆论或事实风险。

评分结果必须输出明细，供人工选题时判断，而不是只给总分。

## 人工确认点

workflow 至少保留两个暂停点：

- `human_select_topic`: 在写作前展示候选选题、评分明细、来源概览和风险提示。只有人工选择选题后才能继续。
- `human_final_review`: 在导出、发布或进入发布集成前展示完整文章包和 `RiskReviewer` 的未解决风险。必须由人工明确批准。

如果后续增加自动导出或微信后台集成，仍不得跳过最终人工确认。

## 来源与风险处理

- 热点采集器应输出来源、URL、标题、摘要、观察时间、热度信号和抽取置信度。
- 研究节点应保留抓取时间和来源类型，方便后续复查。
- 传闻、泄露、社区截图、单一来源和公司负面信息必须进入风险链路。
- 图片提示词不得要求复刻受版权保护角色、LOGO、官方截图、海报、真人肖像或特定在世艺术家风格。
- 审核节点发现阻断风险时，workflow 应回到修改或人工处理，不应继续发布。

## 扩展约定

- 新增 workflow 应放在 `src/game_wechat_agent/workflows/<workflow_name>/`，复用共享配置、模型 profile、prompt registry 和人工 review 能力。
- 新增 Agent prompt 前，应先更新 `docs/prompt-guidelines.md` 的清单和维护规则。
- prompt 输出结构变化时，应同步更新节点解析逻辑、测试样例和本文档。
- 外部 prompt 或 skill 可以作为设计参考，但必须改写为项目内 prompt 后才能进入运行时。
