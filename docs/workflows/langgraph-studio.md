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

启动后，终端会输出本地 API 文档地址和 Studio 地址。打开 Studio 后选择：

```text
game_article
```

## 重要说明

- Studio 运行图时会读取 `.env`。
- 如果没有提供 `raw_hotspots`，工作流会调用真实博查 API。
- 后续文章生成或图片生成节点接入真实模型后，也会消耗真实 API 调用。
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

也可以不传 `raw_hotspots`，让工作流通过博查执行默认游戏行业搜索。此时需要 `.env` 中配置：

```text
BOCHA_API_KEY=
BOCHA_API_BASE=https://api.bochaai.com/v1/web-search
BOCHA_COUNT=8
BOCHA_FRESHNESS=oneWeek
BOCHA_SUMMARY=true
```

## LangSmith Trace

如需追踪节点输入输出，可以在 `.env` 中配置：

```text
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=game-wechat-agent
```
