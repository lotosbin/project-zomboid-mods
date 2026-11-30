# workshop.txt 简介页脚：一次改造的经验复盘

2026-10-05 把仓库 18 份 `workshop.txt` 的简介页脚，从社区约定的字面量
`[ ALERT_CONFIG ] … [ ------ ]`，换成真正的 Steam BBCode 链接小节（提交 `da18d83`）。

本文**不复述字段规格**，只沉淀"怎么判断、怎么复核、怎么提交"这三件事。
要抄格式请去下面这几份：

| 想知道什么 | 去哪看 |
| --- | --- |
| 6 个合法键 / `visibility` / `tags` 白名单 / 上传流程 | `workshop_create.sop.md` §2、§3、§8 |
| 简介排版骨架与两套富文本方言 | `workshop_create.sop.md` §3.4–§3.5、`guides/workshop-txt-guide.md` |
| 富文本怎么定案、17 份怎么批量改写（含 `[ ALERT_CONFIG ]` 的真实来历） | [`pz-workshop-txt-richtext-retrospective.md`](./pz-workshop-txt-richtext-retrospective.md) |
| `[ ALERT_CONFIG ]` 到底谁在读（反汇编结论） | `docs/pz_mod_update_alert_system.md` |
| 一键校验（游戏自己的解析器） | `bin2_workshop_upload_fix/tools/pz_workshop_probe/check_all.sh` |

---

## 0. 事实基线（2026-11-30 复核过，可复现）

| 断言 | 命令 | 结果 |
| --- | --- | --- |
| 18 份都用了新页脚 | `git grep -c "链接 / Links" HEAD -- "*workshop.txt"` | 18 |
| 旧标记已清零 | `git grep -l "ALERT_CONFIG" HEAD -- "*workshop.txt"` | 0 命中 |
| 18 份都能被游戏解析 | `check_all.sh` | `ALL CHECKS PASSED (18 item(s))` |
| 仍有 2 个物品被游戏判"会拒发" | 同上，看 warning 行 | `bin2_viewpoint` = `PreviewDimensions`；`bin2` = `MissingModDotInfo`（详见 §9） |

---

## 1. 先找消费者，再决定"保留还是删除"

**判据**：一个块"看起来像社区约定"≠"有代码在读"。要搜**调用点**，不是搜文本。

本次用了三条独立证据（缺一条都不该动手）：

1. `SteamWorkshopItem.readWorkshopTxt()` 只认 6 个键 —— `workshop_create.sop.md` §3.6 第 1 条；
2. 解析入口是 `getModFileReader(modID, "ChangeLog.md" / "ChangeLog.txt")`，**只读模组目录内的文件**
   —— `docs/pz_mod_update_alert_system.md:13`；
3. `projectzomboid.jar` 全量解包后 `grep -r ALERT_CONFIG` 零命中 —— 同文件 `:10`。

**结论**：写进 `description=` 的那 5 行只是**页面文本**。而且是调试样式的文本，链接不可点。

**反面**：只按旧 SOP 的"原样保留"照做，18 个已发布页面会继续停在调试样式上，一直没人问为什么。

---

## 2. "社区约定"跨文件抄写时，要连带确认消费者是否也跨了文件

这个多余块是**复制出来的**：`[ ALERT_CONFIG ]` 本来只属于 `Changelog.txt`；
2026-10-04 的 `a4490eb`（"为既有模组工坊描述补作者链接"）把它补进了 11 个既有物品的 `workshop.txt`，
同日的模组提交又把它带进新建的物品，于是 18 份全部长了一根多余的手指
（2026-10-05 的统一改写只是**原样保留**，归因见
[`pz-workshop-txt-richtext-retrospective.md`](./pz-workshop-txt-richtext-retrospective.md) §7）。

**规矩**：复制一段约定时，把"谁读它"一起复制。找不到消费者，就不要往界面里加。

**更值得记的一点**：`docs/pz_mod_update_alert_system.md` 早就写明了"本项目两处都写了"。
**文档记录了事实，但不替代判断** —— 事实写得再准，也没人回头问"第二处有没有用"，
它就一直在页面上。定期问一遍"这东西还有消费者吗"，比补文档更有效。

---

## 3. 给"本地看不见的渲染"造一个可断言判据

Steam 页面渲染无法本地复现（本机 `web_fetch` 对 Steam 域名不通），所以验收要降到
**"游戏解析器的输出是否合法"**这一层。

本次用的判据：`Workshop ID:` 必须出现在 `[/list]` **之后**。
未闭合的 BBCode 会把它吞进列表 —— 规则见 `workshop_create.sop.md:256`（§3.5.2 规则 6）。

复现（不需要 Steam）：

```bash
JAVA_DIR="$HOME/Library/Application Support/Steam/steamapps/common/ProjectZomboid/Project Zomboid.app/Contents/Java"
JAVAC="$HOME/Library/Java/JavaVirtualMachines/temurin-25.jdk/Contents/Home/bin/javac"
JAVA="$JAVA_DIR/../PlugIns/jre-aarch64/Contents/Home/bin/java"

"$JAVAC" -nowarn -cp "$JAVA_DIR/projectzomboid.jar" -d /tmp/wtdump \
  bin2_workshop_upload_fix/tools/pz_workshop_probe/WorkshopTxtProbe.java
cd "$JAVA_DIR" && "$JAVA" -Djava.awt.headless=true -cp /tmp/wtdump:projectzomboid.jar \
  WorkshopTxtProbe "$HOME/Zomboid/Workshop/bin2_viewpoint"
```

实测片段（`|…|` 是探针加的边界标记）：

```
|[hr][/hr]|
|[h2]链接 / Links[/h2]|
|[list]|
...
|[/list]|
||
|Workshop ID: null|
```

**注意分工**：dump 模式只打印解析结果；`validateContents` / `PreviewDimensions` 这类
**内容侧**结论只有 `check_all.sh`（`--check` 模式）才报。两个都跑，别只跑一个。

---

## 4. 删一个"锚点"之前，先 grep 谁在拿它当锚点

**事实**：`tools/workshop_requires.py` 的 `write_block()` 用 `[ ALERT_CONFIG` 定位插入点，
见 `bin2_workshop_upload_fix/tools/workshop_requires.py:243` 的 `FOOTER_ANCHORS`。
块一删，它就退到 `tags=`，把依赖小节排到链接页脚**下面**（语义倒挂：内容跑到页脚之后）。

**工序**：
1. `grep -rn "<标记>"` 全仓库（含 `tools/`、`scripts/`，不只 `*.md`）；
2. 改锚点，保留旧锚点做兼容；
3. **`apply=False` 预演，或在 `/tmp` 副本上 `apply=True` 实跑**，看插入位置；
4. 再跑 `check_all.sh`。

**反面**：只跑 `check_all.sh` 发现不了这个问题 —— 它不检查"依赖小节在页脚上方"。
检查器只查它知道的，见第 7 条。

---

## 5. 并发工作区：只提交自己那一块（可移植技巧）

**场景**：同一个 checkout 有另一个会话同时在改文件，`git status` 混在一起，分不清谁的。

**障碍**：纯追加的文档改动是**单个 hunk**，`git add -p` 切不开（本次两个 docs 文件都是这样）。

**三个安全动作**（只动索引，不动工作区）：先把"只含我的内容"的截断版写成 blob，再直接换索引项。

```bash
# ① 写 blob（截断到我的最后一行）
blob=$(python3 - "$path" "$keep" <<'PY'
import subprocess, sys
path, keep = sys.argv[1], int(sys.argv[2])
lines = open(path, encoding="utf-8").read().splitlines()
print(subprocess.run(["git", "hash-object", "-w", "--stdin"],
                     input=("\n".join(lines[:keep]) + "\n").encode(),
                     capture_output=True, check=True).stdout.decode().strip())
PY
)

# ② 换索引项（工作区文件一字不改）
git update-index --cacheinfo 100644,"$blob","$path"

# ③ 三步验证
git diff --cached --stat                       # 只有我的
git diff                                       # 只剩对方的
git show :"$path" | grep -c "<对方的标题>"      # 应为 0
```

**为什么安全**：`hash-object -w` + `update-index` 只写 `.git/index`，工作区一字不改；
对方未提交的内容仍在工作区，随时可以自己提交。

**绝对不能用的**：`git checkout -- <file>`、`git stash`、`git commit -a`
—— 都会连带丢弃或提交对方未完成的内容。

---

## 6. 实测数字要带口径，别写死

- 本次踩到：写完"最大 `submit` **4706 字节**"，2 分钟后就变成 **5471**
  —— 另一个会话正在扩写同一个文件；
- 8 周后复核：已经到 **7789 字节**（`bin2_npc_extension`，`check_all.sh` 2026-11-30 实测），
  `bin2_b42` 7525 —— **离 8000 上限只剩约 200 字节**。

**写法**：`约 N KB（YYYY-MM-DD 实测，以 check_all.sh 输出为准）`。
不要把易变事实写成常量，否则下一个人会照着一个假数字做决策。

---

## 7. 工具通过 ≠ 内容合理

2026-10-05 当时 `check_all.sh` 是全绿的，而页面上那 5 行是死配置。
检查器只查它知道的：标签白名单 / 非法键 / 值里字面量 `description=` / BBCode 配平 / 8000 字节。

**实践**：自动化保证下限，判断力负责上限。每次"全绿"之后，再问一句
**"这东西在页面上长什么样？谁在读它？"**

---

## 8. 下次照做（清单）

- [ ] 要删 / 改一个块：`git grep` 它是谁的锚点（含 `tools/`、`scripts/`）
- [ ] 改完跑 `check_all.sh`（游戏自己的解析器；注意它现在还会报 `validateContents` 和
      "Mod ID 行缺失"两类 warning）
- [ ] 抽 1 份 dump，确认 `Workshop ID:` 在 `[/list]` 之后
- [ ] 简介接近 8000 字节时先量再加（这套链接页脚实测 **495 字节**：7 行 `description=` + 换行）
- [ ] 文档里的数字带口径
- [ ] 并发工作区只暂存自己的部分，提交前 `git diff` 复查
- [ ] 提交后 `git grep -l "<旧标记>" HEAD -- "*workshop.txt"` 确认清零

---

## 9. 未决项（交接）

| 项 | 事实（2026-11-30 复核） | 建议 |
| --- | --- | --- |
| `bin2_viewpoint/preview.png` | 1024×1024 → `validateContents = PreviewDimensions`，游戏会拒绝发布 | 用 `bin2_workshop_upload_fix/tools/make_images.py` 重出 256×256（会换美术，需作者确认） |
| `bin2` 物品 | `validateContents = MissingModDotInfo`；该物品是 B41 布局（`Contents/mods/<ModId>/mod.info`，**无版本目录**），B42 的校验要求版本目录或 `common/` | 已发布（`id=3479213779`）。若要用当前游戏版本重新上传，得改目录布局；改不改由作者定 |
| `bin2_npc_extension` 简介 | `submit` 7789 / 8000 字节 | 再加内容会超限，先裁剪再写 |
| `bin2_b42` 简介 | `submit` 7525 / 8000 字节 | 同上，余量仅 475 字节 |
