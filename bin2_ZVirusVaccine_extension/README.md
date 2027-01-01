# bin2_ZVirusVaccine_extension

> **实验室药剂配方桥接** —— 把「药剂buff」(SuBuffPotion) 的 17 种药剂，接入「僵尸病毒疫苗」(ZVirusVaccine42BETA) 的实验室体系。
>
> Mod ID：`bin2_ZVirusVaccine_SuBuffPotion`（保持不变）｜ 工坊物品目录：`bin2_ZVirusVaccine_extension`
> 工坊 id：[3867750437](https://steamcommunity.com/sharedfiles/filedetails/?id=3867750437)（2027-01-01 首次上传，已回填到 workshop.txt）
> 归属：`bin2` 系列 ｜ 版本：1.0.0 ｜ 最低游戏版本：Build 42.14
> 登记：2026-12-02 首次创建；2027-01-01 从 bin2 的 B42 工坊合集拆分为独立物品

---

## 1. 这是什么

一个**纯脚本桥接模组**。它不新增物品、不改上游文件，只是在自有脚本里声明 17 条 `craftRecipe`，把
「药剂buff」的药剂挂到「僵尸病毒疫苗」已有的两个工位上：

| 工位标签（上游注册） | 游戏内工位 | 配方数 |
| --- | --- | --- |
| `ZVirusVaccine42BETA:ChemistrySet` | 化学实验台 | 7 |
| `ZVirusVaccine42BETA:Workbench` | 实验室工作台 | 10 |

产出的全部是「药剂buff」原有药剂，右键使用菜单照常可用。

---

## 2. 依赖（必需）

| 模组 | Mod ID | 工坊 | 作用 | 缺失时 |
| --- | --- | --- | --- | --- |
| 僵尸病毒疫苗 | `ZVirusVaccine42BETA` | [3615135168](https://steamcommunity.com/sharedfiles/filedetails/?id=3615135168) | 提供化学实验台 / 实验室工作台与实验室原料链 | 本模组无法启用 |
| 药剂buff | `SuBuffPotion` | [3648911095](https://steamcommunity.com/sharedfiles/filedetails/?id=3648911095) | 提供 17 种药剂物品与使用效果 | 本模组无法启用 |

两个依赖都写在 `mod.info` 的 `require=` 里。

---

## 3. 目录结构

```
bin2_ZVirusVaccine_extension/                 ← 工坊物品根（上传时选这一层）
├── workshop.txt                              # 工坊元数据（首次上传不写 id）
├── changelog.txt                             # 面向玩家的更新说明（不进工坊包）
├── preview.png                               # 工坊预览图 256×256（上传向导硬要求）
├── README.md                                 # 本文件（不进工坊包）
└── Contents/mods/bin2_ZVirusVaccine_SuBuffPotion/42/
    ├── mod.info                              # id=bin2_ZVirusVaccine_SuBuffPotion
    ├── Changelog.txt                         # 游戏内更新弹窗读这个
    ├── poster.png                            # 模组列表海报 512×512
    └── media/
        ├── scripts/recipes_SuBuffPotionLab.txt
        └── lua/shared/Translate/{CN,EN}/{Recipes.json,Tooltip.json}
```

> 只有 `Contents/` 会被上传到工坊；物品根的 `changelog.txt`、`README.md` 是给人看的，不进工坊包。

---

## 4. 17 条配方

### 化学实验台（`ZVirusVaccine42BETA:ChemistrySet`）

| 配方 id | 产出 | 核心原料 | 技能 |
| --- | --- | --- | --- |
| SuChemVirucideSolution | 病毒抑制剂 | 次氯酸钠烧瓶 + 双氧水烧瓶 + 注射器 | Doctor:4 |
| SuChemNoxVaccine | 诺克斯病毒疫苗 | 抗体试管 + 白细胞烧瓶 + 纯水烧瓶 + 注射器 | Doctor:5 |
| SuChemGrowthFactorSerum | 组织生长因子 | 抗体试管 + 血浆烧瓶 + 注射器 | Doctor:4 |
| SuChemBrainSedative | 脑脊液镇静剂 | CmpSyringeWithBrainFluidLow + 纯水烧瓶 | Doctor:4 |
| SuChemSteroidTincture | 类固醇药剂 | 硫酸铵烧瓶 + 双氧水烧瓶 + PillsBeta | Doctor:4 |
| SuChemFrenzyInject | 狂暴针剂 | 双氧水烧瓶 + AlcoholRippedSheets×2 + PillsAntiDep + 注射器 | Doctor:3 |
| SuChemSymbiosisSerum | 病毒共生血清 | 感染血试管 + MatInfectedBlood + AlcoholRippedSheets + 注射器 | Doctor:5 |

### 实验室工作台（`ZVirusVaccine42BETA:Workbench`）

| 配方 id | 产出 | 核心原料 | 技能 |
| --- | --- | --- | --- |
| SuWorkEpinephrine | 肾上腺素 | Pills×2 + AlcoholRippedSheets + PillsAntiDep | Doctor:2 |
| SuWorkEphedrine | 麻黄素 | PillsAntiDep + AlcoholRippedSheets×2 + PillsBeta | Doctor:2 |
| SuWorkOpioidTincture | 吗啡注射剂 | PillsSleepingTablets×2 + AlcoholRippedSheets×2 + AlcoholBandage | Doctor:3 |
| SuWorkCaffeineShot | 咖啡因注射剂 | Pills + PillsVitamins + AlcoholRippedSheets | Doctor:1 |
| SuWorkTaurineDrink | 牛磺酸补充剂 | Pills + PillsVitamins×2 + AlcoholRippedSheets | Doctor:1 |
| SuWorkGabaSupplement | γ-氨基丁酸 | PillsSleepingTablets + AlcoholRippedSheets + Disinfectant | Doctor:2 |
| SuWorkZomStopCapsule | 僵立停（单粒） | PillsBeta + PillsSleepingTablets + AlcoholRippedSheets | Doctor:3 |
| SuWorkZomStopDose | 僵立停（整份） | PillsBeta×2 + PillsSleepingTablets×2 + AlcoholRippedSheets×2 | Doctor:4 |
| SuWorkAntidote | 吗丁啉 | Disinfectant + PillsSleepingTablets + AlcoholRippedSheets×2 | Doctor:2 |
| SuWorkColdMedicine | 速效感冒药 | Pills×2 + AlcoholRippedSheets×2 + AlcoholBandage | Doctor:2 |

---

## 5. 桥接原理

「僵尸病毒疫苗」在 `media/registries.lua` 里用 `ItemTag.register(...)` 注册工位标签；工位实体通过
`component CraftBench { Recipes = ZVirusVaccine42BETA:ChemistrySet, }` 收集标签。第三方模组只要在
`craftRecipe` 里打同样的 `Tags`，配方就会出现在对应工位的制作菜单里 —— 不需要改上游任何文件。

```txt
-- 上游 entity_LabChemistrySet.txt
component CraftBench
{
    Recipes = ZVirusVaccine42BETA:ChemistrySet,
}
```

```txt
-- 本模组 recipes_SuBuffPotionLab.txt（节选）
craftRecipe SuChemNoxVaccine
{
    Tags = ZVirusVaccine42BETA:ChemistrySet,
    ...
}
```

液体配方沿用上游标准写法：容器行 `item 1 [LabItems.LabFlask] mode:destroy flags[IsFull],` 与
流体行 `-fluid 0.2 [PurifiedWater],` 成对出现。

---

## 6. 已知限制

- **尚未在游戏内完整实测**：开发机 `media/scripts` 环境不全；配方语法已用游戏自带解析器离线校验通过。
- **解锁方式**：统一 `NeedToBeLearn = False`。上游研究书用物品定义的 `LearnedRecipes` 字段，第三方无法追加配方；这里用「材料难度」当门槛。
- **不含 3 个急救包**：急救包走 `OnCreate` 回调，不是独立合成链，不在本模组范围。
- **联机**：纯脚本配方、无自定义网络同步；但服务端与客户端都要安装两个依赖与本模组。

---

## 7. 发布 / 维护

### 7.1 上传前必须同步到游戏目录（真实拷贝，不能用软链）

PZ 的上传向导只读 `~/Zomboid/Workshop/<物品文件夹>/`。这个文件夹**必须是真实目录**。
它不能是指向仓库、也不能是指向外置卷的软链。

原因：软链会让游戏进程去打开仓库所在的外置卷（例如 `/Volumes/StorageMacMini`）。
游戏进程没有该卷的访问权限，`FileInputStream.open0` 抛出 `Operation not permitted`。
`SteamWorkshopItem.validatePreviewImage` 把这个 IO 异常统一报成「preview.png 无法读取 / 格式错误」，
同目录的 `readWorkshopTxt` 也会一起失败。**报错文案误导，真实原因是权限打不开。**

改完仓库后，每次上传前先同步：

```bash
cd /Volumes/StorageMacMini/liubinbin/Github/lotosbin/project-zomboid-mods

# 1) 工坊物品目录：上传向导从这里读
rsync -a --delete bin2_ZVirusVaccine_extension/ \
  ~/Zomboid/Workshop/bin2_ZVirusVaccine_extension/

# 2) 本地测试用：让游戏主菜单的 Mods 列表能看到本模组
rsync -a --delete \
  bin2_ZVirusVaccine_extension/Contents/mods/bin2_ZVirusVaccine_SuBuffPotion/ \
  ~/Zomboid/mods/bin2_ZVirusVaccine_SuBuffPotion/
```

`--delete` 让仓库里已删除的文件在 staging 里也不残留。同步后核对两边完全一致：

```bash
diff -r bin2_ZVirusVaccine_extension ~/Zomboid/Workshop/bin2_ZVirusVaccine_extension \
  && echo "staging 与仓库一致"
```

staging 是真实拷贝，**不会自动跟随仓库**。所以每次改完仓库、上传之前，都要重跑上面的 `rsync`。

本物品根有 `sync.sh`，把上面两条 `rsync` 与 `diff` 核对固化成单命令：

```bash
./sync.sh            # 同步 + 核对
./sync.sh --check    # 只核对，不改动
```

目标若是软链，`sync.sh` 会直接报错退出，不做自动删除 —— 先看清它指向哪里，再手动 `rm`。

### 7.2 上传

1. 用 PZ 的「上传工坊物品」向导选择 `~/Zomboid/Workshop/` 下的本物品文件夹（含 `workshop.txt` 的那一层）。
2. `workshop.txt` 的 `id=` 由向导在首次上传时写回（本物品已回填为 `3867750437`），之后提交回仓库。
3. 发布前把 `visibility` 改成 `public`（开发期可用 `private`）。
4. 版本更新时同步改：`mod.info` 的 `modversion`、`workshop.txt` 描述里的版本、`changelog.txt`、`Contents/.../Changelog.txt`。

### 7.3 上传前自检

| 检查项 | 要求 | 怎么查 |
| --- | --- | --- |
| `preview.png` 存在 | 必须在物品根 | `ls` |
| 尺寸 | 正方形，边长 256 或 512（本仓库统一 256） | `file preview.png` |
| 体积 | 不超过 1000 KB | `ls -l` |
| 可解码 | 能被游戏自带 `PNGDecoder` 读取 | 见下 |
| `Contents/mods/<id>/mod.info` | 存在且 `id=` 正确 | `grep '^id='` |

最可靠的判定是直接跑游戏自己的校验代码。用引擎 jar 里的 `SteamWorkshopItem.validateContents()`，
返回 `null` 才算通过（返回字符串就是错误码，例如 `PreviewDimensions`、`PreviewFormat`）：

```bash
JAR="/Users/liubinbin/Library/Application Support/Steam/steamapps/common/ProjectZomboid/Project Zomboid.app/Contents/Java/projectzomboid.jar"
mkdir -p /tmp/pzvalid && cd /tmp/pzvalid
cat > TestValidate.java <<'EOF'
import java.nio.file.*;
import zombie.core.znet.SteamWorkshopItem;

public class TestValidate {
    public static void main(String[] args) throws Exception {
        for (String folder : args) {
            SteamWorkshopItem it = new SteamWorkshopItem(folder);
            String err = it.validateContents();
            System.out.println(folder + " -> " + err);
        }
    }
}
EOF
javac -nowarn -cp "$JAR" -d . TestValidate.java
java -cp "$JAR:/tmp/pzvalid" TestValidate \
  "$HOME/Zomboid/Workshop/bin2_ZVirusVaccine_extension"
```

输出 `... -> null` 才算能上传。

---

## 8. 参考

- 本模组工坊页：https://steamcommunity.com/sharedfiles/filedetails/?id=3867750437
- 工坊物品创建 SOP（本仓库）：`workshop_create.sop.md`
- 开发日志：`docs/develop_log_2026-12-02.md`
- ZVirusVaccine42BETA 工坊页：https://steamcommunity.com/sharedfiles/filedetails/?id=3615135168
- SuBuffPotion 工坊页：https://steamcommunity.com/sharedfiles/filedetails/?id=3648911095
