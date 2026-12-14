# 脚本职责表（脚本改名/重构后按职责重找，不要跳步）

| 职责 | 本项目脚本 | 等价做法（脚本丢失时） |
|--|--|--|
| 单实例 + WS 通道检查 | `03-工具脚本\check_single_instance.py` | 请求 `http://127.0.0.1:8080/health`；WS 看后台日志有无「初始化 XianyuLive」 |
| 读排期表取下一条 | `03-工具脚本\preflight.py --next` | 解析排期表未完成行，取最早的日期 + 商品目录 + 价格 |
| 全量自检 | `03-工具脚本\selfcheck.py` | 见 `failure-codes.md` 的自检项清单 |
| 发布 | `03-工具脚本\publish_item.py <folder> <price>` | Playwright 打开 `/publish`，填标题描述、传 ≤9 图、改分类为「其他服务」、点发布、读回 url 与文本 |
| 失败定位 | `03-工具脚本\diagnose_publish.py <report>` | 按 `failure-codes.md` 人工判读四个字段 |
| 查重 | `_probe\_check_dup.py` | 拉个人页，比对标题 + 价格是否重复 |
| 回查在架 | `03-工具脚本\check_my_items.py` | 拉 `personal?userId=<uid>`，列出商品卡与状态 |
| 回写排期 | `03-工具脚本\update_schedule.py` | 在该行末尾追加 `｜已发布 <item_id> <price>`，并在追踪表加一行 |
| 登录态探针 | `_probe\_probe_login_state.py` | 打开 `/publish` 与 `personal`，看页面上是否出现账号昵称（不要看「我发布的」菜单） |
| 出码 | `_probe\qr_serve.py 8899` | 起本地 HTTP 服务，55 秒刷新一次二维码，扫完把 cookie 写库 |
| 文案生成 | `_probe\_make_50copy.py` | 维护商品 DATA 表（标题 + 一行身份），批量写各目录 `文案.md` |
| 文案体检 | `_probe\_copy_lint.py` | 字数上限、禁用句式、AI 味正则；输出必须「需要处理 0 个」 |
| 漏发顺延 | `03-工具脚本\roll_forward.py` | 把未发布的排期条目顺延到下一个发布日，只改日期列 + 备份 |

## 路径约定

本技能默认：`<root>` = 流水线仓库根，`<py>` = `xianyu-super-butler\.venv\Scripts\python.exe`（后台服务所在虚拟环境，Playwright 与依赖都装在里面）。

搬到别的账号时只需替换三处：账号 id（用于拉个人页）、`XIANYU_BASE` 端口、排期表位置。脚本逻辑不用动。
