# 游戏公众号文章 Workflow

本文档描述 `game_wechat_agent` 的首个 LangGraph workflow：游戏行业微信公众号文章生成。该 workflow 的目标是从热点发现开始，经人工选题确认、研究、分析、写作、视觉规划和风险审查，产出可交给人工最终 review 的文章包。

运行时行为应只依赖本仓库代码、配置和 `src/game_wechat_agent/prompts/agents/` 下的项目内 prompt，不依赖 Codex skills、外部 skill repo、个人 prompt 目录或 IDE 专属能力。

## 当前推荐入口

当前先不接入微信公众号发布，推荐使用“输入游戏名直出文章包”的简化入口：

```powershell
uv run game-wechat-agent draft-game-article 三角洲行动
uv run game-wechat-agent draft-game-article 穿越火线
```

该入口对应 LangGraph Studio 中的 `auto_game_article` 图。入口状态只需要传入：

```json
{
  "game_name": "三角洲行动",
  "enable_image_generation": false
}
```

简化流程会先让轻量模型根据 `game_name` 规划近期热点搜索词，覆盖新闻、版本更新、
玩家讨论、商业化/赛事/联动等角度；随后并行执行真实搜索，整理候选热点，再让轻量模型
自动选择最适合写作的选题，最后生成文章草稿、图片提示词和来源列表。它不会进入
`human_select_topic` / `human_final_review` 两个人工 interrupt，也不会自动发布。

如果需要真实生成图片，可把 `enable_image_generation` 设为 `true`，或命令行增加
`--generate-images`。默认只生成图片提示词，避免草稿阶段消耗图片额度。

## 目标

- 发现浏览器或搜索来源中的游戏行业热点。
- 对热点进行标准化、去重、聚类和可解释评分。
- 在写作前由人工选择选题。
- 针对游戏行业主题生成研究材料、分析结论、公众号长文草稿和视觉提示词。
- 在任何发布或导出动作前进行风险审查和人工最终确认。

## 输入

建议 workflow 入口状态包含：

- `game_name`: 简化入口使用的游戏名，例如“三角洲行动”“穿越火线”。传入后会优先围绕该游戏搜索近期热点。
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
- `score_breakdown`: 选题评分明细，来自 `selected_topic.score`。
- `title_candidates`: 标题候选。
- `recommended_title`: 推荐标题。
- `article_summary`: 文章摘要。
- `markdown_draft`: Markdown 正文草稿。
- `cover_image_prompt`: 封面图提示词和负面提示词。
- `inline_image_prompts`: 正文配图提示词列表。
- `image_assets`: 启用真实图片生成时产生的图片元数据和本地输出路径；未启用时为空列表。
- `source_list`: 来源 URL、标题、来源、发布时间或抓取时间。
- `review_findings`: 审核结论、必须修改项、建议修改项和残余风险。
- `human_review_status`: 人工最终 review 状态。

## 最终状态字段

完成态 `GameArticleState` 应能在 LangGraph Studio 中直接检查以下字段。字段名应保持稳定，新增字段时需要同步更新节点解析逻辑、测试和本文档。

| 字段 | 类型/结构 | 写入节点 | 说明 |
| --- | --- | --- | --- |
| `account_profile` | `AccountProfile` | `load_account_profile` | 公众号定位、读者画像、语气和关注标签。 |
| `raw_hotspots` | `list[HotspotRecord]` | `collect_game_hotspots` 或入口状态 | 原始热点。入口已传入时不调用博查；未传入时由博查采集。 |
| `normalized_hotspots` | `list[HotspotRecord]` | `normalize_and_cluster_topics` | 标准化、去重、质量过滤后的热点。应保留过滤或降权原因，便于 Studio 排查。 |
| `candidate_topics` | `list[CandidateTopic]` | `score_candidate_topics` | 候选选题、来源标题、标签和可解释评分。 |
| `topic_review_status` | `pending \| approved \| cancelled` | `human_select_topic` | 选题人工确认状态。`cancelled` 时不得继续写作。 |
| `selected_topic` | `CandidateTopic` | `human_select_topic` | 人工通过 interrupt/resume 选择的候选选题。 |
| `research_note` | `ResearchNote` | `research_selected_topic` | 关键事实、来源列表和待核实问题。 |
| `analysis_depth` | `quick \| deep` | `route_analysis_depth` | 后续分析深度。深度分析会调用分析 Agent。 |
| `analysis_brief` | `str` 或结构化 brief | `game_industry_analyst` / `build_analysis_brief` | 行业分析结论和写作角度。 |
| `ai_game_brief` | 结构化 brief，可为空 | `ai_game_signal_researcher` | 仅当选题标题、摘要、标签或研究材料出现 AI/game 交叉信号时写入。 |
| `outline` / `writing_brief` | `list[str]` 或结构化写作 brief | `plan_article_outline` | 长文结构、核心论点、证据使用计划和不确定性。 |
| `article_draft` | 结构化草稿或 Markdown | `wechat_longform_writer` | 标题候选、摘要、Markdown 正文和来源映射。 |
| `image_plan` | `dict` 或结构化图片方案 | `visual_director` | 封面和正文配图提示词。即使不生成真实图片也必须写入。 |
| `image_assets` | `list[ImageAsset]` | `generate_image_assets` | 启用图片生成时写入模型、尺寸、输出路径、provider 响应 ID 等元数据。二进制文件只落在被 Git 忽略的运行时目录。 |
| `review_findings` | 结构化审核结果 | `risk_reviewer` | 阻断风险、警告、修改建议、来源问题和残余风险。 |
| `final_package` | `ArticlePackage` | `build_final_package` | 供最终人工 review 或后续导出的完整发布包。 |
| `final_review_status` | `pending \| approved \| rejected` | `human_final_review` | 最终人工确认状态。`approved` 前不得触发发布导向集成。 |
| `human_review_requests` | `list[dict]` | 两个人工节点 | 记录 interrupt payload、resume 决策、审批人、时间和拒绝原因。 |
| `node_metadata` | `dict[str, dict]` | 各节点 | 记录节点耗时、外部调用、模型 profile、重试和错误摘要，便于 Studio 调试。 |

## 发布包结构

`final_package` 是人工最终 review 的主对象，也是后续导出或发布集成的唯一输入。建议结构如下：

```json
{
  "selected_topic": {
    "title": "国产独立游戏在 Steam 新品节获得关注",
    "summary": "多款国产独立游戏进入海外玩家视野。",
    "tags": ["Steam", "独立游戏", "出海"],
    "score": {
      "player_discussion_heat": 0.74,
      "industry_value": 0.82,
      "account_fit": 0.88,
      "opinion_potential": 0.79,
      "evidence_availability": 0.70,
      "timeliness": 0.85,
      "risk_score": 0.18
    }
  },
  "title_candidates": [
    "国产独立游戏出海，真正该看的不只是热闹",
    "从 Steam 新品节看国产独立游戏的新变化"
  ],
  "recommended_title": "国产独立游戏出海，真正该看的不只是热闹",
  "article_summary": "文章从玩家讨论、发行策略和品类变化三个角度分析国产独立游戏获得关注的原因。",
  "markdown_draft": "# 国产独立游戏出海...",
  "source_list": [
    {
      "title": "来源标题",
      "url": "https://example.com/news",
      "source": "example",
      "published_at": "2026-05-27T00:00:00+08:00",
      "retrieved_at": "2026-05-27T12:00:00+08:00"
    }
  ],
  "image_prompts": {
    "cover": {
      "prompt": "微信公众号封面图，游戏行业分析风格...",
      "negative_prompt": "不要出现具体厂商 LOGO、受版权保护角色、官方截图或真人肖像"
    },
    "inline": [
      {
        "slot": "industry-structure",
        "prompt": "信息图风格：热点来源、玩家讨论、行业影响三层结构。"
      }
    ]
  },
  "image_assets": [
    {
      "slot": "cover",
      "provider": "openai_compatible",
      "model": "gpt-image-2",
      "path": "outputs/game_article/<run_id>/images/cover.png",
      "mime_type": "image/png",
      "width": 1024,
      "height": 1024
    }
  ],
  "review_findings": {
    "blocking_risks": [],
    "warnings": ["部分社区反馈只有单一来源，需要在正文中降低确定性。"],
    "suggestions": ["补充发行方公开信息。"],
    "source_issues": []
  },
  "unresolved_risks": ["最终发布前需人工复核全部来源链接。"]
}
```

发布包不得包含 API key、Cookie、登录态、未授权素材原始文件或可绕过人工 review 的发布指令。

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
  -> generate_image_assets (optional)
  -> risk_reviewer
  -> build_final_package
  -> human_final_review
  -> END
```

简化自动文章图 `auto_game_article` 的结构如下：

```text
START
  -> load_account_profile
  -> plan_game_hotspot_queries    # 轻量模型根据 game_name 生成搜索关键词列表
  -> collect_game_hotspots        # 并行执行搜索并过滤低质量结果
  -> normalize_and_cluster_topics
  -> score_candidate_topics
  -> select_topic_with_model      # 轻量模型从候选热点中自动选题
  -> research_selected_topic
  -> route_analysis_depth
  -> build_analysis_brief
  -> ai_game_signal_researcher (conditional)
  -> plan_article_outline
  -> wechat_longform_writer
  -> visual_director
  -> generate_image_assets (optional)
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
| `generate_image_assets` | 在启用图片生成时调用真实图片 provider 并记录元数据 | `image_assets` |
| `risk_reviewer` | 审查事实、来源、版权、语气和发布风险 | `review_findings` |
| `build_final_package` | 组装最终发布包，供最终人工 review 使用 | `final_package` |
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

两个节点都应使用 LangGraph interrupt/resume，而不是读取环境变量或自动通过：

- `human_select_topic` 的 interrupt payload 必须包含候选选题、评分解释、来源摘要、风险提示和 resume schema。resume 后需要校验 `selected_topic_index` 或 `selected_topic_title` 是否存在于候选列表。
- `human_final_review` 的 interrupt payload 必须包含 `final_package`、图片元数据、来源列表、审核发现和未解决风险。resume 后只有 `decision=approve` 才能写入 `final_review_status=approved`；`reject` 必须记录拒绝原因并停止发布导向流程。

## 外部 API 调用说明

调试和联调时必须明确哪些节点会消耗真实外部服务：

| 节点 | 触发条件 | 外部服务 | 必需配置 | 说明 |
| --- | --- | --- | --- | --- |
| `collect_game_hotspots` | 入口状态没有 `raw_hotspots` | 博查搜索 API | `BOCHA_API_KEY`, `BOCHA_API_BASE`, `BOCHA_COUNT`, `BOCHA_FRESHNESS`, `BOCHA_SUMMARY` | 使用默认游戏行业查询采集热点；缺少配置应明确失败，不生成模拟数据。 |
| `game_industry_analyst` / `build_analysis_brief` | 深度分析或实现启用 LLM 调用 | OpenAI-compatible LLM | `LLM_PROVIDER`, `LLM_API_BASE`, `LLM_API_KEY`, `LLM_REASONING_MODEL` | 使用 `GameIndustryAnalyst` prompt 和 reasoning profile。 |
| `ai_game_signal_researcher` | 选题出现 AI 工具、AIGC、AI NPC、AI 基建、AI 公司等信号 | OpenAI-compatible LLM | `LLM_API_BASE`, `LLM_API_KEY`, `LLM_REASONING_MODEL` | 仅条件路由触发，输出传给大纲和写作。 |
| `plan_article_outline` | 需要结构化写作 brief | OpenAI-compatible LLM | `LLM_API_BASE`, `LLM_API_KEY`, 对应 reasoning/writing profile | 汇总研究、分析和可选 AI-game brief。 |
| `wechat_longform_writer` | 起草文章 | OpenAI-compatible LLM | `LLM_API_BASE`, `LLM_API_KEY`, `LLM_WRITING_MODEL` | 使用 `WechatLongformWriter` prompt，输出标题候选、摘要、正文和来源映射。 |
| `visual_director` | 生成图片提示词 | OpenAI-compatible LLM | `LLM_API_BASE`, `LLM_API_KEY`, `LLM_IMAGE_PROMPTING_MODEL` | 只生成 prompt，不生成图片文件。 |
| `generate_image_assets` | `article_constraints.enable_image_generation=true` 或等价运行配置 | OpenAI-compatible image API | `LLM_API_BASE`, `LLM_API_KEY`, `IMAGE_PROVIDER`, `IMAGE_MODEL` | 真实生成图片并写入被 Git 忽略的运行时目录。关闭时跳过外部图片调用。 |
| `risk_reviewer` | 最终包审核 | OpenAI-compatible LLM | `LLM_API_BASE`, `LLM_API_KEY`, `LLM_REVIEW_MODEL` | 使用 `RiskReviewer` prompt 产出阻断风险、警告和建议。 |

如需避免真实博查调用，在 Studio 或测试入口显式传入 `raw_hotspots`。如需避免真实图片调用，保持图片生成开关关闭；此时仍会生成 `image_plan`，但 `image_assets` 应为空。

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
