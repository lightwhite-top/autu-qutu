# AGENTS.md

## 项目定位

本项目是面向游戏行业微信公众号的 LangGraph 多 Agent 文章生成系统。系统需要支持热点搜索、选题筛选、资料研究、文章生成、图片提示词生成、风险审核和发布包输出，并为后续更多工作流预留扩展空间。

## 开发原则

- 项目运行时能力必须由仓库内代码、配置和 prompt 文件定义，不依赖 Codex skills、IDE 私有 prompt、个人全局目录或外部 skill 仓库。
- 新增工作流必须放在 `src/game_wechat_agent/workflows/<workflow_name>/` 下，共享能力放在 `config/`、`llm/`、`agents/`、`integrations/` 或 `workflows/common/`。
- 修改应保持局部化，避免为了当前 workflow 重塑公共架构。
- 新增复杂逻辑必须配套测试；外部调用必须通过接口隔离，联调时使用真实配置和真实服务，单元测试只覆盖纯函数、静态输入和失败分支。

## Python 与依赖

- 使用 `uv` 管理虚拟环境、依赖和命令运行。
- 常用命令：
  - `uv sync`
  - `uv run pytest`
  - `uv run ruff check .`
  - `uv run mypy src`
- 不要直接提交 `.venv/`、缓存、真实输出包或浏览器临时数据。

## 配置与密钥

- 所有真实 API key 必须通过环境变量或本地 `.env` 注入，禁止写入源码、测试快照、文档示例或 OpenSpec 文档。
- `.env.example` 只能包含变量名和占位值。
- 第三方大模型必须通过 provider 配置接入，节点代码不得硬编码 API base、模型名或 key。

## Agent 与 Prompt 规范

- 运行时 Agent prompt 放在 `src/game_wechat_agent/prompts/agents/`。
- Agent 行为通过项目内 prompt 和 `agents/registry.py` 管理，禁止运行时读取 `.codex/skills` 或用户全局 skill 目录。
- Prompt 应说明职责、输入、输出结构、边界条件和风险约束。
- 修改 prompt 时，需要确认对应测试或结构校验仍然通过。

## LangGraph 工作流规范

- 主流程使用显式状态图表达，不把业务流程交给自由对话式 supervisor 随机决定。
- 人工审核节点必须保存可恢复状态，至少覆盖选题确认和最终发布包确认。
- 外部浏览器、搜索、图片生成、微信发布等能力必须通过 `integrations/` 接口隔离。
- 节点输出应尽量使用 Pydantic 模型或 TypedDict，避免无结构字符串在节点间传递。

## 验证要求

- 完成变更前尽可能运行：
  - `uv run ruff check .`
  - `uv run mypy src`
  - `uv run pytest`
  - `openspec.cmd validate --all --strict`
- 如果某项验证无法运行，必须说明原因和风险。
