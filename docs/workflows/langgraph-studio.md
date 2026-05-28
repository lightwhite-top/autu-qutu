# LangGraph Studio 调试

本项目使用 LangGraph 官方本地开发服务器和 Studio 调试 `game_article` 工作流。

## 前置条件

先安装依赖：

```powershell
uv sync
```

项目已经包含 `langgraph-cli[inmem]` 开发依赖，并提供 `langgraph.json`。

## 启动

```powershell
uv run langgraph dev
```

`langgraph.json` 使用 `.env.langgraph`，避免 Windows 工具链按 GBK 读取带中文注释的 `.env` 时失败。
首次使用时可以从 `.env.langgraph.example` 复制一份本地 `.env.langgraph`，并填写与 `.env` 相同的真实配置。

`.env.langgraph` 是本地文件，不应提交。该文件建议只写 `KEY=value`，不要写中文注释，避免 LangGraph CLI 或 Windows 工具链按错误编码读取。当前 `langgraph.json` 明确配置：

```json
{
  "env": ".env.langgraph"
}
```

最小可用配置如下：

```text
LLM_PROVIDER=openai_compatible
LLM_API_BASE=https://provider.example/v1
LLM_API_KEY=
LLM_TIMEOUT_SECONDS=60
LLM_MAX_RETRIES=2
LLM_SCREENING_MODEL=
LLM_REASONING_MODEL=
LLM_WRITING_MODEL=
LLM_REVIEW_MODEL=
LLM_IMAGE_PROMPTING_MODEL=
IMAGE_PROVIDER=
IMAGE_MODEL=
BOCHA_API_KEY=
BOCHA_API_BASE=https://api.bochaai.com/v1/web-search
BOCHA_COUNT=8
BOCHA_FRESHNESS=oneWeek
BOCHA_SUMMARY=true
```

启动后，终端会输出本地 API 文档地址和 Studio 地址。打开 Studio 后选择：

```text
game_article
```

## 重要说明

- Studio 运行图时会读取 `.env.langgraph`，不是普通 `.env`。
- 如果没有提供 `raw_hotspots`，`collect_game_hotspots` 会调用真实博查 API。
- LLM-backed 节点启用后，`game_industry_analyst`、`ai_game_signal_researcher`、`plan_article_outline`、`wechat_longform_writer`、`visual_director`、`risk_reviewer` 会通过配置的 OpenAI-compatible provider 消耗真实 LLM 调用。
- 图片生成启用后，`generate_image_assets` 会通过共享的 `LLM_API_BASE` / `LLM_API_KEY` 和 `IMAGE_MODEL` 调用真实图片 API；未启用时只保留图片提示词。
- 调试时建议先使用少量查询和明确的测试输入。

## 示例输入

可以在 Studio 中传入已有热点，避免触发真实搜索：

```json
{
  "raw_hotspots": [
    {
      "source": "manual",
      "title": "国产独立游戏在 Steam 新品节获得关注",
      "summary": "多款国产独立游戏进入海外玩家视野，体现出品类和发行策略变化。",
      "observed_at": "2026-05-27T00:00:00+00:00",
      "popularity_signal": "manual seed",
      "extraction_confidence": 0.8,
      "tags": ["Steam", "独立游戏", "出海"]
    }
  ]
}
```

也可以不传 `raw_hotspots`，让工作流通过博查执行默认游戏行业搜索。此时需要 `.env.langgraph` 中配置：

```text
BOCHA_API_KEY=
BOCHA_API_BASE=https://api.bochaai.com/v1/web-search
BOCHA_COUNT=8
BOCHA_FRESHNESS=oneWeek
BOCHA_SUMMARY=true
```

完整调试时建议显式传入运行目标和图片开关，便于观察条件路由：

```json
{
  "run_goal": "生成一篇游戏行业微信公众号深度文章",
  "article_constraints": {
    "target_words": 2500,
    "enable_ai_game_enrichment": true,
    "enable_image_generation": false,
    "image_count": 2
  },
  "raw_hotspots": [
    {
      "source": "manual",
      "title": "AI NPC 工具开始进入中小团队游戏制作流程",
      "summary": "部分团队尝试用 AI NPC、剧情生成和运营素材工具降低内容生产成本。",
      "observed_at": "2026-05-27T00:00:00+08:00",
      "popularity_signal": "manual seed",
      "extraction_confidence": 0.82,
      "tags": ["AI", "NPC", "研发工具", "游戏行业"]
    }
  ]
}
```

这类输入会绕过博查，但仍可能在后续 LLM 节点触发真实模型调用。若只想检查前半段路由，应在本地配置中使用可控的测试 provider，或在实现层关闭对应外部调用。

## 选题确认 Interrupt

当图运行到 `human_select_topic` 时，应暂停并在 Studio 中显示类似 payload：

```json
{
  "type": "topic_approval",
  "message": "请选择一个候选选题，或取消本次运行。",
  "candidates": [
    {
      "index": 0,
      "title": "AI NPC 工具开始进入中小团队游戏制作流程",
      "summary": "部分团队尝试用 AI NPC、剧情生成和运营素材工具降低内容生产成本。",
      "score": {
        "player_discussion_heat": 0.72,
        "industry_value": 0.86,
        "account_fit": 0.84,
        "opinion_potential": 0.80,
        "evidence_availability": 0.68,
        "timeliness": 0.82,
        "risk_score": 0.24
      },
      "source_summaries": ["manual: AI NPC 工具开始进入中小团队游戏制作流程"],
      "risk_hints": ["AI 工具效果和成本收益需要来源支撑，避免过度断言。"]
    }
  ],
  "resume_schema": {
    "action": "select | cancel",
    "selected_topic_index": "number, action=select 时必填",
    "comment": "string, 可选"
  }
}
```

在 Studio 的 resume 输入中选择第一个选题：

```json
{
  "action": "select",
  "selected_topic_index": 0,
  "comment": "选这个，AI 与游戏结合度高，适合做行业分析。"
}
```

取消运行时使用：

```json
{
  "action": "cancel",
  "comment": "候选来源不足，先停止。"
}
```

节点 resume 后必须校验索引是否存在。校验通过后写入 `selected_topic` 和 `topic_review_status=approved`；取消时写入 `topic_review_status=cancelled`，并停止后续写作链路。

## 最终 Review Interrupt

当图运行到 `human_final_review` 时，应暂停并显示完整发布包、图片元数据、来源列表、审核发现和未解决风险。示例 payload：

```json
{
  "type": "final_review",
  "message": "请审核最终文章包。只有 approve 会允许进入发布导向流程。",
  "final_package": {
    "selected_topic": "AI NPC 工具开始进入中小团队游戏制作流程",
    "title_candidates": [
      "AI NPC 进入中小团队流程，游戏行业该看什么",
      "从 AI NPC 工具看内容生产的新边界"
    ],
    "article_summary": "文章讨论 AI NPC 工具在中小团队中的使用场景、成本收益和风险边界。",
    "markdown_draft": "# AI NPC 进入中小团队流程...",
    "source_list": [
      {
        "title": "AI NPC 工具开始进入中小团队游戏制作流程",
        "source": "manual",
        "url": null
      }
    ],
    "image_prompts": {
      "cover": {
        "prompt": "微信公众号封面图，游戏行业分析风格，聚焦 AI NPC 工具和研发流程。",
        "negative_prompt": "不要出现具体厂商 LOGO、受版权保护角色、官方截图或真人肖像。"
      },
      "inline": []
    },
    "image_assets": [],
    "review_findings": {
      "blocking_risks": [],
      "warnings": ["当前来源较少，正文应降低确定性。"],
      "suggestions": ["补充公开案例或厂商公告。"],
      "source_issues": ["manual 来源需要人工复核。"]
    },
    "unresolved_risks": ["最终发布前需确认来源覆盖充分。"]
  },
  "resume_schema": {
    "decision": "approve | reject",
    "reviewer": "string",
    "reason": "string, decision=reject 时必填",
    "required_changes": "string[], 可选"
  }
}
```

批准发布包：

```json
{
  "decision": "approve",
  "reviewer": "editor",
  "reason": "来源和风险已人工确认，可以进入导出或发布准备。"
}
```

驳回发布包：

```json
{
  "decision": "reject",
  "reviewer": "editor",
  "reason": "来源不足，不能支撑 AI NPC 已经规模化进入生产流程的判断。",
  "required_changes": [
    "补充至少两个公开来源",
    "降低标题和摘要中的确定性表述"
  ]
}
```

驳回时节点应写入 `final_review_status=rejected`、记录拒绝原因，并阻止任何发布导向集成继续执行。

## 外部调用排查

在 Studio 中调试真实调用时，优先检查以下字段：

| 节点 | 真实调用 | 避免调用的方法 |
| --- | --- | --- |
| `collect_game_hotspots` | 未传 `raw_hotspots` 时调用博查 | 在初始 state 中传入 `raw_hotspots` |
| `game_industry_analyst` / `build_analysis_brief` | 启用深度分析 LLM 调用时调用 reasoning model | 使用不触发深度分析的标签，或使用测试 provider |
| `ai_game_signal_researcher` | 选题含 AI/game 信号时调用 reasoning model | 传入非 AI 选题，或关闭 AI-game enrichment 开关 |
| `wechat_longform_writer` | 起草正文时调用 writing model | 使用测试 provider 或受控短输入 |
| `visual_director` | 规划图片 prompt 时调用 image prompting model | 使用测试 provider |
| `generate_image_assets` | 图片生成开关打开时调用 image API | 保持 `enable_image_generation=false` |
| `risk_reviewer` | 最终审核时调用 review model | 使用测试 provider 或短文章包 |

真实服务缺少配置时应失败并指出缺少的环境变量，不应静默回退到模拟数据。

## LangSmith Trace

如需追踪节点输入输出，可以在 `.env.langgraph` 中配置：

```text
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=game-wechat-agent
```
