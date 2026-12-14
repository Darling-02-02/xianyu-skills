# xianyu-skills

两条沉淀下来的实操技能，来自一条真实跑起来的闲鱼自动化流水线（自营生信服务账号，300+ 天、上百次发布、踩过的坑都在里面）。都可以直接装进 Claude Code / DSH / 任何支持 `SKILL.md` 的 agent 里用。

| Skill | 解决什么 | 为什么值得用 |
|:--|:--|:--|
| [`xianyu-listing-pipeline`](xianyu-listing-pipeline/SKILL.md) | 闲鱼商品从排期到上架的完整流程：预检 → 自检 → 发布 → 验收 → 回写 | 闲鱼网页端的"成功"经常是假的：未登录时给你看「猜你喜欢」、点不到按钮也可能发出去、分类会被静默改判。这套流程的每一步都要求可核对的物证（item_id、页面商品卡、排期表那行状态） |
| [`competitor-copy-mining`](competitor-copy-mining/SKILL.md) | 把同行的在售商品变成标题决策：采集原文 → 只统计事实 → 关键词覆盖矩阵找缺口 → 四条判据决定改不改 | 同行列表是免费搜索词库，同时也是谎言库。这套流程一边捞"买家真会搜的词"，一边把"包过/永久/秒发"和"按需出显著结果"这类表述扔回去 |

## 安装

```bash
git clone https://github.com/Darling-02-02/xianyu-skills.git
cp -r xianyu-skills/xianyu-listing-pipeline  ~/.claude/skills/
cp -r xianyu-skills/competitor-copy-mining    ~/.claude/skills/
```

DSH：把目录放进 profile 的 `skills/` 下即可；`SKILL.md` 的 frontmatter 同时给两个平台用。

## 需要你自备的东西

技能里的脚本路径写成 `<root>` / `<py>` 占位，指你自己的工作副本：

- `<root>`：流水线仓库根（含 `03-工具脚本/`、`02-待发布素材/`）
- `<py>`：装了 Playwright 的 Python（本项目用后台服务同款虚拟环境）

`xianyu-listing-pipeline/references/script-map.md` 给了每个脚本的职责和"脚本丢了怎么等价重写"，所以即使你没有原仓库的脚本，也能照着职责自己搭一遍。

## 边界

- 只覆盖**自营账号**的发布与选词，不含多账号、刷量、代运营。
- `competitor-copy-mining/scripts/coverage.py` 是纯统计工具（n-gram 提词 + 想要数加权 + 价格中位过滤），不联网、不调模型。
- 技能内所有"不要做"条目都对应一次真实故障，改之前先看原因。

## License

MIT
