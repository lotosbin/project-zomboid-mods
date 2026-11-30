# workshop.txt 富文本：从字节码定案到 17 份批量改写

2026-10-05 那一轮的两件事：先回答"`workshop.txt` 的富文本格式是什么"，再把仓库全部
`workshop.txt` 批量改写一遍。

本文**只沉淀方法**（怎么定义问题、怎么证明、怎么批量改而不丢东西）。要抄格式、要查字段规格，
去下面这几份：

| 想知道什么 | 去哪看 |
| --- | --- |
| 6 个合法键 / `tags` 白名单 / `visibility` / 上传流程 | [`workshop_create.sop.md`](../workshop_create.sop.md) §3、§8 |
| 简介排版骨架、两套富文本方言与标签表 | 同上 §3.4–§3.5；[`guides/workshop-txt-guide.md`](../guides/workshop-txt-guide.md) |
| 简介页脚（`[ ALERT_CONFIG ]` → 真链接小节）那一轮，以及"判断 / 复核 / 提交" | [`pz-workshop-txt-retrospective.md`](./pz-workshop-txt-retrospective.md) |
| 一键校验（游戏自己的解析器） | `bin2_workshop_upload_fix/tools/pz_workshop_probe/check_all.sh` |

---

## 0. 事实基线（2026-11-30 复核，可复现）

| 断言 | 命令 | 结果 |
| --- | --- | --- |
| 现在共 18 份，全部能被游戏解析 | `./bin2_workshop_upload_fix/tools/pz_workshop_probe/check_all.sh` | `ALL CHECKS PASSED (18 item(s))` |
| 当年那轮改了 17 份、删了 1 份 | `git show --name-status be93f80 -- '*workshop.txt'` | `17 M` + `1 D`（整笔提交共 25 个文件） |
| 当年最终最大 `submit` | 2026-10-05 会话内的 `check_all.sh` 输出（该数值**不可**从仓库复现，只作历史对照） | 3534 字节（`bin2_viewpoint`） |
| 现在最大 `submit` | `check_all.sh`（2026-11-30 19:3x） | **7789**（`bin2_npc_extension`，余 211）；次大 7525（`bin2_b42`，余 475） |
| 两个物品会被游戏判"拒发" | 同上，看 warning 行 | `bin2_viewpoint` = `PreviewDimensions`；`bin2` = `MissingModDotInfo` |

> 数字口径：以上都是 **2026-11-30 19:3x 本机实测**，以 `check_all.sh` 输出为准。
> 简介还在长，**别把 7789 当成常数值**（见 §6）。

---

## 1. 一个词，三种载体：先分家，再回答

用户只给了五个字："**workshop.txt 富文本格式**"。这句话至少有三种读法，而三种读法的答案**完全不同**：

| 显示位置 | 读的文件 | 富文本方言 | 渲染者 |
| --- | --- | --- | --- |
| Steam 工坊物品页的简介 | 物品根 `workshop.txt` 的 `description=` | Steam BBCode | Steam 网页 / 客户端 |
| 游戏内 Mods 列表的描述 | `<版本目录>/mod.info` 的 `description=` | `<LINE>` / `<RGB:r,g,b>` / `<SIZE:…>` | 游戏 `ISRichTextPanel` |
| 游戏内上传向导的简介输入框 | 上面那份 `workshop.txt` | 纯文本，**不预览** BBCode | —— |

**教训**：同一个字段名（`description=`）在三个位置代表三种东西。**先画归属表，再回答**；
否则很容易把 `mod.info` 的 `<RGB:…>` 当成 `workshop.txt` 的语法，写出来的东西在页面上是一串尖括号。

**判据**（各一句）：

- `SteamWorkshopItem.readWorkshopTxt()` 只认 6 个键，且对文本只做 trim / 拼接 / 追加；
- `SteamWorkshop.SubmitWorkshopItem()` → `n_SetItemDescription(getSubmitDescription())`，**逐字透传**；
- `media/lua/client/OptionScreens/ModSelector/ModInfoPanelDesc.lua:33` 用
  `ISRichTextPanel:setText(modInfo:getDescription())` 渲染 `mod.info` 那份。

---

## 2. 平台侧渲染无法本地复现时，把验收降到"透传是否逐字保留"

2026-10-05 那天本机 `web_fetch` 对 Steam 域名一律返回 `resolves to a non-public IP`，页面在本地
渲染不出来。所以**不要**把验收标准定成"页面好看" —— 那是不可断言的。降到能断言的那一层：

> **输入什么，`getDescription()` / `getSubmitDescription()` 就还回什么。**

这条可断言，而且它覆盖了游戏侧的主要风险（转义 / 剥离 / 吞行）。它**不覆盖**内容侧规则
（`validateContents`：预览图尺寸、`mod.info` 是否在版本目录或 `common/`），那些要靠 `--check`。

复现（不需要 Steam）：

```bash
JAVA_DIR="$HOME/Library/Application Support/Steam/steamapps/common/ProjectZomboid/Project Zomboid.app/Contents/Java"
JAVAC="$HOME/Library/Java/JavaVirtualMachines/temurin-25.jdk/Contents/Home/bin/javac"
JAVA="$JAVA_DIR/../PlugIns/jre-aarch64/Contents/Home/bin/java"

"$JAVAC" -nowarn -cp "$JAVA_DIR/projectzomboid.jar" -d /tmp/wtdump \
  bin2_workshop_upload_fix/tools/pz_workshop_probe/WorkshopTxtProbe.java
cd "$JAVA_DIR" && "$JAVA" -Djava.awt.headless=true -cp /tmp/wtdump:projectzomboid.jar \
  WorkshopTxtProbe "$HOME/Zomboid/Workshop/bin2_workshop_upload_fix"
```

当时实测（`|…|` 是探针加的边界标记）——**标记逐字保留、空行由空 `description=` 贡献、注释行消失、
正文里字面量 `description=` 被删**：

```
|description=[h1]中文标题[/h1]|   ← 输入
|[h1]中文标题[/h1]|               ← 解析结果（一字不差）
||                               ← 空 description= 贡献的空行
|  ← 两个空格打头的缩进（写在  之后）|   ← 正文里的 "description=" 被删掉了
```

**分工提醒**：dump 模式只答"文本层"；`validateContents`（`PreviewDimensions` / `MissingModDotInfo`）
这类**内容侧**结论只有 `--check` 才报。两个都跑。

### 2.1 未验证的条目要显式标注，网络一恢复就去证伪

当天标签表是从"Steam 平台文档"写的，但我**没抓到页面**，于是在 SOP 里写了"本次未做真实上传验证"。
2026-11-30 网络恢复，第一件事就是把官方排版说明页抓下来核对 —— 结果**我那张表里有 2 条是没被官方列表
支持的**：

| 我原来写的 | 官方列表 | 处置 |
| --- | --- | --- |
| `[img]图片URL[/img]` | **未列出** | 移到"官方列表里没有、别依赖"一栏 |
| `[previewyoutube=视频ID][/previewyoutube]` | **未列出**；官方推荐"直接粘 YouTube 链接"自动生成小组件 | 同上，并补上"裸 URL 自动小组件"这一行（YouTube / Steam 商店 / 工坊链接） |

同时补上两条官方确认的：`[quote=作者]` 可带作者、`[table]`/`[tr]`/`[th]`/`[td]`（支持
`noborder=1` / `equalcells=1`）。

**教训**：写"平台能力"时，**把"没验证"写在结论旁边**，不要只写在文末的免责句里 ——
免责句没人回头读，而表格会被当成事实抄进下一个文档（这次就被抄进了 SOP 与指南两份）。
网络恢复后的第一个动作，应该是去**证伪**自己那张表，而不是继续往上加条目。

---

## 3. 批量改写的三步：基线 → 不变量 → 事实差分

17 份一起改，最大的风险不是"改错一处"，而是"**某处悄悄少了东西**"。用三个动作兜住：

### 3.1 先跑检查器 —— 它会替你发现"不该存在的文件"

动手前先跑一次 `check_all.sh` 拿基线。基线当场抓到一个我没想到的东西：

```
17_bin2_Contents_mods_Respawn2   ok  BAD  0   311/330   1 issue(s)
      ! tags 不在白名单: [(空)]
```

`bin2/Contents/mods/Respawn2/workshop.txt` —— 游戏只在**物品根**读 `workshop.txt`，这份在 `Contents/`
里的只会作为模组内容被打包上传，`tags=` 还是空的。它没有任何作用，属于历史遗留（SOP §9 早已点名）。

**教训**：批量任务的第一步**永远是先量基线**。检查器最先发现的往往不是"格式错"，而是
"这个文件本来就不该存在"。

### 3.2 字段不变量：只改该改的

批量改文案时，字段是**不变量**。用脚本对比 `HEAD` 与工作树，逐份断言：

```python
# 只比 4 个字段：id / visibility / version / title
old = subprocess.run(['git','show',f'HEAD:{f}'],capture_output=True,text=True).stdout
new = open(f, encoding='utf-8').read()
diffs = [k for k in ('id','visibility','version','title') if parse(old)[k] != parse(new)[k]]
```

结果：**17 份全部 OK，只有 1 处差异** —— `bin2_XantjiRecycleEverything` 的标题补了一个缺失的空格
（`bin2 的Xantji's…` → `bin2 的 Xantji's…`）。差异必须是**你能说出口的意图**，否则就是事故。

这条规则还挡住了一个诱惑：当时那 **5 份** `visibility=private` 的未发布物品（两份羊驼、两套封面、
viewpoint），**不趁批量改公开**。发布与否是作者的决定，不是"顺便优化"。

### 3.3 事实标记差分：抓"重写时丢事实"

重写最隐蔽的损失是**丢事实**：一个版本号、一个工坊 id、一个 URL、一个选项名。
做法是把"事实标记"抽出来做差集 —— 只比机器能认的形态：

```python
TOK = re.compile(r'https?://[^\s,]+|\\?[A-Za-z][A-Za-z0-9_]*\.[A-Za-z][A-Za-z0-9_]+|\d+(?:\.\d+)+|\d{3,}')
missing = [t for t in dict.fromkeys(TOK.findall(old)) if t not in TOK.findall(new)]
```

第一次跑出来 **4 项**，逐条解释：

| 丢失标记 | 归属 | 判定 |
| --- | --- | --- |
| `0.1.0` | A-Life 简介 | **过时值**，实测 `Config.VERSION = "0.1.5"` ⇒ 改成 0.1.5 |
| `214` | tikitown 简介 | **过时值**，实点 JSON 键 = 223（另一份 84 → 172）⇒ 改成实测值 |
| `1.2` | bin2_b42 简介 | 旧版 changelog 行，改结构时合并掉了 ⇒ 可接受 |
| `ZombieBuddy.jar` | viewpoint 简介 | ⚠️ **真丢了** —— 安装说明里的 `-javaagent:ZombieBuddy.jar` 被我压掉了 ⇒ 补回 |

补回后复跑，只剩 3 项，全部是**故意的订正**。

**教训**：差集不负责判断"该不该丢"，它只负责**让每一个丢失都必须被解释一次**。
这一次它抓到了 1 个真损失，而那 1 个正好是玩家最需要的安装参数。

---

## 4. 最贵的错误是"静默丢行"

`readWorkshopTxt()` 对不认识的行**不报错、直接忽略**。于是"漏写 `description=` 前缀"这种错误
在游戏侧毫无症状 —— 那一行在页面上凭空消失，日志里一个字都没有。

本次工具当场抓到了我自己犯的这个错：

```
16_bin2_XantjiRecycleEverything   ...
      ! 非法的键（会被忽略）: [L6 没有 '=': （XantjiRecycleEverything_CN v1.0.13，versionMin 42.15）。]
```

（那行是上一行的续行，我忘了写 `description=`。）

**纪律**：检查这类"行前缀格式"的工具，必须**同时读原始文本和解析结果** ——
只读解析结果的检查器看不见"少了一行"，只能看见"少了一段"。

同理，`description` 值里出现字面量 `description=` 会被 `replace()` 删掉，也只有对照原文才看得见。

---

## 5. 简介是第二份事实来源，它会和实现漂移

批量巡一遍就发现三处"简介写的已经不是代码里的事实"：

| 物品 | 简介原写 | 实际 | 证据 |
| --- | --- | --- | --- |
| `bin2_viewpoint` | 快捷键 F9 / F10 | **Ctrl+Alt+D 控制面板**，且已从"渲染探针"长成 2.2.0 的 3D 管线 | `README.md` 的"快捷键为什么不用功能键"、`Vp.VERSION = "2.2.0"` |
| A-Life 扩展 | 日志 `Bootstrap loaded (v0.1.0)` | `v0.1.5` | `Config.lua:16` + `Bootstrap.lua:146` |
| `bin2_tikitown` | 214 条 / 84 条 | **223 / 172** | 逐份 `Translate/**/*.json` 数键 |

**教训**：`workshop.txt` 是**第二份事实来源**。改了 `mod.info`、快捷键、条目数，就要同步改简介。
`check_all.sh` 只能保格式；**内容一致性没有任何自动闸门**（这条与页脚复盘 §7"工具通过 ≠ 内容合理"同源）。

---

## 6. 数字要带口径 —— 而且这批数字正在接近上限

- 会话末尾我测到 `submit` 最大 **3534** 字节；**同一天**晚些时候，页脚改造又给每份加了约 166 字节
  （[`develop_log_2026-10-05.md`](./develop_log_2026-10-05.md) 课题四：18/18 份，每份净 +166 字节），
  这个数字当场作废 —— 所以它只适合写"某时刻的实测"，不适合当资料引用；
- 2026-11-30 复核：**7789**（`bin2_npc_extension`）/ **7525**（`bin2_b42`），距 8000 只剩
  **211 / 475 字节**。

**写法**：`约 N 字节（YYYY-MM-DD 实测，以 check_all.sh 输出为准）`。

**预警**：那两个物品的简介**已经没有再加一段的空间**（一条列表项大约 60–120 字节）。
下一次要加内容，先裁再写 —— 或者先想清楚"这行到底该不该出现在页面上"。

---

## 7. 一次更正：`[ ALERT_CONFIG ]` 不是我搬进 `workshop.txt` 的

页脚复盘 §2 写的是"2026-10-05 那轮'统一优化'把它照抄进了 `workshop.txt`"。**这句归因不成立。**

证据（都在 git 里，可复跑）：

```bash
# 最早把 ALERT_CONFIG 写进 workshop.txt 的提交
git log --oneline -S "ALERT_CONFIG" -- '*workshop.txt'        # 最早的 = a4490eb（2026-10-04）
git show -s --format='%ad %s' a4490eb
# 2026-10-04 12:16:55  chore: … 并为既有模组工坊描述补作者链接
#   └ 提交正文：11 个既有模组的 workshop.txt：在描述末尾补 [ ALERT_CONFIG ] 作者链接块

# 我动手前（be93f80 的父提交）已经有几份带这个块
git grep -l "ALERT_CONFIG" be93f80^ -- '*workshop.txt' | wc -l    # → 18
```

也就是说：那 18 份（17 份物品根 + 1 份物品内的历史遗留）**在我改写之前就已经全部带着这个块**，
2026-10-05 那轮是**原样保留**（当时 SOP §3.4 的骨架就是这么要求的），不是搬进来的。

页脚复盘的现象与教训（"复制一段约定时，把'谁读它'一起复制"）依然成立，只是**责任轮次是 2026-10-04
的"补作者链接"那次，不是 10-05 的统一改写**。

**教训（这才是本条的价值）**：复盘里写"谁引入的"，要用 `git log -S` 或 `git grep <commit>^` **定案**，
不要用"最近一次大改"去推断。两条命令各跑一次就有答案；而"最近一次大改"这个直觉，把责任错算到了
10-05 那一轮（真值是 10-04 的 `a4490eb`）。

---

## 8. 下次照做（批量改简介的清单）

- [ ] 先 `check_all.sh` 拿基线，**先看它报的"不该存在的文件"**
- [ ] 用 SOP §3.4 的骨架改，不改 `id=` / `visibility=` / `version=`
- [ ] 改完跑字段不变量对比（`id` / `visibility` / `version` / `title`），差异必须能说出口
- [ ] 跑事实标记差分（URL / 点号标识符 / 多位数字），**每个丢失项写一句解释**
- [ ] 抽 1 份 dump，确认空行对、缩进对、`Workshop ID:` 在 `[/list]` 之后
- [ ] 再跑一次 `check_all.sh`，要 `ALL CHECKS PASSED`
- [ ] 顺便核对简介与 `mod.info`：快捷键 / 版本号 / 条目数是否还一致
- [ ] 简介接近 8000 字节时**先量再写**（当前最紧 211 字节）
- [ ] 只提交自己那块，`git diff --cached --stat` 复查后再 commit

---

## 9. 参考

- 游戏侧判据：`projectzomboid.jar` → `zombie.core.znet.SteamWorkshopItem`（`readWorkshopTxt` /
  `getSubmitDescription`）、`zombie.core.znet.SteamWorkshop`（`SubmitWorkshopItem`）
- 游戏内富文本标签表：`media/lua/client/ISUI/ISRichTextPanel.lua` 的 `processCommand()`；
  消费方 `media/lua/client/OptionScreens/ModSelector/ModInfoPanelDesc.lua`
- 工具：[`WorkshopTxtProbe.java`](../bin2_workshop_upload_fix/tools/pz_workshop_probe/WorkshopTxtProbe.java)
  （`--check` 批量自检）、[`check_all.sh`](../bin2_workshop_upload_fix/tools/pz_workshop_probe/check_all.sh)
- 规格：[`workshop_create.sop.md`](../workshop_create.sop.md) §3.4–§3.6、
  [`guides/workshop-txt-guide.md`](../guides/workshop-txt-guide.md)
- 关联复盘：[`pz-workshop-txt-retrospective.md`](./pz-workshop-txt-retrospective.md)（页脚改造那一轮）
- Steam 侧标签表：官方「Text Formatting」页 <https://steamcommunity.com/comment/Guide/formattinghelp>
  （2026-11-30 抓取核对，据此订正 2 条，见 §2.1）；长度上限 Steamworks `ISteamRemoteStorage`
  <https://partner.steamgames.com/doc/api/ISteamRemoteStorage>（`k_cchPublishedDocumentDescriptionMax`）
- 过程记录：[`develop_log_2026-10-05.md`](./develop_log_2026-10-05.md) 课题一 / 课题二；
  [`rolling_log.md`](./rolling_log.md) 的 2026-10-05 两条
