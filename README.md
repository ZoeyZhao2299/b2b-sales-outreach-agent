# B2B 销售拓客与自动邮件 Agent Skill

这是一个基于 [Agent Skills 开放规范](https://agentskills.io/) 的开源 B2B 销售拓客 Agent Skill，覆盖 B2B sales、lead generation、sales prospecting、customer acquisition（拓客）、public business email discovery（公开企业邮箱发现）、CRM enrichment、lead qualification、personalized cold email automation（个性化冷邮件自动化）、去重、审批门禁与投递状态追踪。

本仓库不包含任何真实组织信息、平台凭证、客户数据、专属行业分类、发件人身份或历史投递记录。仓库内只提供合成示例，以及不会写入 CRM、不会发送邮件的本地运行器。

## 两个层级如何配合

这套方案由两个相互配合的层级组成：

```text
用户的自然语言指令
  → Agent 加载 SKILL.md
  → Skill 选择流程并执行安全门禁
  → 通用运行器校验数据、生成预览和保存运行状态
  → 私有 Adapter 在获得明确确认后执行 CRM 写入或邮件发送
```

- **公开 Skill 层**：理解指令、规范流程、验证数据、生成预览、控制确认门禁。
- **私有运行层**：保存组织配置、CRM 和邮箱连接方式、密钥、真实线索及投递记录。

没有私有 Adapter 时，本 Skill 仍可完成配置检查、批次初始化、线索校验、模板路由和邮件预览，但不会执行任何外部写入或发送操作。

## 仓库结构

```text
.
├── .agents/skills/b2b-sales-outreach-agent/
│   ├── SKILL.md                 # Agent 工作指令
│   ├── agents/openai.yaml       # Skill 界面元数据
│   ├── scripts/outreach.py      # 无外部副作用的通用运行器
│   ├── references/              # 配置、Adapter 和发布安全规范
│   └── assets/starter/          # 完全合成的起始配置与模板
├── scripts/install_skill.py     # 跨 Agent 安装器
├── scripts/audit_public_release.py
├── tests/
├── AGENTS.md
└── .github/workflows/ci.yml
```

标准 Skill 位于：

```text
.agents/skills/b2b-sales-outreach-agent/SKILL.md
```

支持扫描 `.agents/skills` 的 Agent 可以直接发现它。对于使用其他 Skill 目录的客户端，可以使用本仓库提供的安装器。不原生支持 Agent Skills 的 Agent，可以读取根目录中的 `AGENTS.md`，或者由用户明确指定 `SKILL.md`。

没有任何一种文件格式能够保证被所有 Agent 自动发现，因此本仓库同时提供标准目录、安装器和 `AGENTS.md` 三种接入方式。

## 快速验证

进入仓库后运行：

```bash
SKILL=.agents/skills/b2b-sales-outreach-agent
STARTER=$SKILL/assets/starter

python3 $SKILL/scripts/outreach.py \
  --config $STARTER/organization.example.json \
  check-config

python3 $SKILL/scripts/outreach.py \
  --config $STARTER/organization.example.json \
  validate \
  --payload $STARTER/payload.example.json \
  --batch example-batch
```

示例模板默认全部处于未批准状态。正式使用前必须先检查渲染结果，再逐个批准允许使用的模板或目标组。

## 安装给不同 Agent

安装器默认只预览来源和目标位置，不会写入文件。加入 `--install` 后才会实际安装。

推荐安装到通用的用户级 Agent Skills 目录：

```bash
python3 scripts/install_skill.py --target agents --scope user --install
```

其他内置目标：

```bash
python3 scripts/install_skill.py --target claude --scope user --install
python3 scripts/install_skill.py --target opencode --scope user --install
python3 scripts/install_skill.py --target codex --scope user --install
```

安装到指定项目：

```bash
python3 scripts/install_skill.py \
  --target agents \
  --scope project \
  --project-root /path/to/project \
  --install
```

对于没有内置目标的 Agent，可使用自定义目录：

```bash
python3 scripts/install_skill.py \
  --destination /path/to/agent/skills/b2b-sales-outreach-agent \
  --install
```

如果目标目录已经存在，安装器会停止。只有确认需要替换旧版本时才使用 `--force`。

## 接入一个新组织

不要直接在公开仓库中填写真实配置。建议将起始文件复制到独立的私有工作目录：

```bash
cp -R .agents/skills/b2b-sales-outreach-agent/assets/starter /path/to/private-workspace/config
```

然后：

1. 修改组织标识、时区、目标分组和数量配额。
2. 将通用字段映射到实际 CRM 字段。
3. 在私有目录中添加邮件模板，默认保持 `approved: false`。
4. 将凭证放入 Secret Manager 或被 Git 忽略的环境文件。
5. 实现符合 `references/adapter-contract.md` 的私有 Adapter。
6. 先运行 `check-config`，再用合成数据运行 `validate`。
7. 生成完整预览并获得明确确认后，才允许执行外部写入或发送。

详细配置字段见：

```text
.agents/skills/b2b-sales-outreach-agent/references/configuration.md
```

## 通用运行命令

```bash
python3 .agents/skills/b2b-sales-outreach-agent/scripts/outreach.py \
  --config /path/to/organization.json \
  check-config

python3 .agents/skills/b2b-sales-outreach-agent/scripts/outreach.py \
  --config /path/to/organization.json \
  init-run \
  --run-dir /path/to/run \
  --batch batch-id

python3 .agents/skills/b2b-sales-outreach-agent/scripts/outreach.py \
  --config /path/to/organization.json \
  validate \
  --payload /path/to/payload.json \
  --batch batch-id

python3 .agents/skills/b2b-sales-outreach-agent/scripts/outreach.py \
  --config /path/to/organization.json \
  prepare \
  --records /path/to/records.json \
  --batch batch-id \
  --output-dir /path/to/campaign

python3 .agents/skills/b2b-sales-outreach-agent/scripts/outreach.py \
  --config /path/to/organization.json \
  status \
  --run-dir /path/to/run
```

## 内置安全规则

- 只记录公开且可核验的企业联系方式，不猜测、拼接或购买私人邮箱。
- 校验邮箱格式、联系方式类型、批次内唯一性和禁用邮箱前缀。
- 每条记录保留规定数量的公开证据链接。
- 按名称、域名和邮箱进行批次去重。
- 校验目标组配额、必填字段、评分和优先级。
- 模板默认不获批准，未批准的模板不能进入发送清单。
- CRM 写入和邮件发送前必须先生成 dry run，并在当前对话中获得明确确认。
- 使用幂等标记跳过已经成功处理的记录。
- 只有明确进入正常投递流程的邮件才能更新联系状态。
- “已被服务商接受”不等同于“最终送达”，异步退信与回复仍需持续监控。

邮箱校验只能证明格式、公开来源和批次规则符合要求，不能保证邮箱所有权或最终可投递性。生产环境可以通过私有 Adapter 增加合规的 DNS 或邮箱验证，但仍不得推断私人联系方式。

## 运行测试与公开发布审计

每次准备公开提交前运行：

```bash
python3 -m unittest discover -s tests -v
python3 scripts/audit_public_release.py .
```

审计器会检查：

- 常见凭证和平台 ID 格式；
- 非示例邮箱；
- 真实运行产物和投递记录；
- 环境文件、Token 和疑似密钥；
- 已知的组织或服务商标记。

GitHub Actions 会在每次 push 和 pull request 时重复运行测试与隐私审计。

## 发布到 GitHub

首次公开发布前，先确认测试和审计全部通过，然后创建一个空的 GitHub 公共仓库：

```bash
git add .
git commit -m "Initial public release"
gh repo create b2b-sales-outreach-agent --public --source=. --remote=origin --push
```

当前目录已经初始化为 `main` 分支，因此不需要再次运行 `git init`。

如果没有安装 GitHub CLI，可以在 GitHub 网站创建空仓库，然后运行：

```bash
git remote add origin https://github.com/your-account/b2b-sales-outreach-agent.git
git push -u origin main
```

推送前务必再次运行公开发布审计。真实组织配置、公司模板、客户线索、生成邮件、运行日志和投递记录必须始终保留在私有仓库或私有工作目录中。

## 参与贡献

贡献规范见 `CONTRIBUTING.md`。所有示例必须使用 `.example`、`.test` 或 `.invalid` 域名与合成身份；不得在 Issue、Pull Request 或代码中提交真实联系方式和凭证。

## 开源协议

本项目使用 MIT License，详见 `LICENSE`。
