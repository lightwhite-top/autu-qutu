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

## 简化用法：输入游戏名生成文章

当前推荐先使用 `draft-game-article` 命令：输入一个游戏名，系统会搜索近期热点，
自动选择评分最高的方向，并生成文章草稿、图片提示词、来源列表和风险提示。

```powershell
uv run game-wechat-agent draft-game-article 三角洲行动
uv run game-wechat-agent draft-game-article 穿越火线
```

默认不会真实生成图片，只输出图片提示词；如需调用图片生成接口，可增加：

```powershell
uv run game-wechat-agent draft-game-article 三角洲行动 --generate-images
```

该简化流程不接入微信公众号发布，也不会自动发文。命令会直接输出文章标题、
摘要、Markdown 正文、图片提示词和来源列表，供人工继续编辑。

## LangGraph Studio

本项目支持 LangGraph 官方 Studio 调试：

```powershell
uv run langgraph dev
```

详情见 `docs/workflows/langgraph-studio.md`。
