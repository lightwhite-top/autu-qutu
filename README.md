# Game WeChat Agent

面向游戏行业微信公众号的 LangGraph 多 Agent 文章生成系统。

## 开发环境

```powershell
uv sync
uv run pytest
uv run ruff check .
uv run mypy src
```

## 配置

复制 `.env.example` 为本地 `.env`，填写第三方大模型和图片生成服务配置。真实 API key 不应提交到仓库。

## 第一条工作流

`game_article` 工作流负责：

- 浏览器/搜索热点采集
- 游戏行业选题筛选
- 人工选题确认
- 资料研究
- 长文生成
- 图片提示词生成
- 风险审核
- 发布包输出

## LangGraph Studio

本项目支持 LangGraph 官方 Studio 调试：

```powershell
uv run langgraph dev
```

详情见 `docs/workflows/langgraph-studio.md`。
