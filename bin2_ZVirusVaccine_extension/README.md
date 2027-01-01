# bin2_ZVirusVaccine_extension

> **实验室药剂配方桥接** —— 把「药剂buff」(SuBuffPotion) 的 17 种药剂，接入「僵尸病毒疫苗」(ZVirusVaccine42BETA) 的实验室体系。
>
> Mod ID：`bin2_ZVirusVaccine_SuBuffPotion`（保持不变）｜ 工坊物品目录：`bin2_ZVirusVaccine_extension`
> 工坊 id：**待上传后回填**（首次上传前 workshop.txt 不写 `id=`，向导会创建新物品并写回）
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
├── preview.png                               # 工坊预览图 512×512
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

1. 用 PZ 的「上传工坊物品」向导选择本目录（含 `workshop.txt` 的那一层）。
2. 首次上传前 `workshop.txt` **不要写 `id=`**；向导会创建新物品并把 id 写回，之后提交回仓库。
3. 发布前把 `visibility` 改成 `public`（开发期可用 `private`）。
4. 版本更新时同步改：`mod.info` 的 `modversion`、`workshop.txt` 描述里的版本、`changelog.txt`、`Contents/.../Changelog.txt`。

---

## 8. 参考

- 工坊物品创建 SOP（本仓库）：`workshop_create.sop.md`
- 开发日志：`docs/develop_log_2026-12-02.md`
- ZVirusVaccine42BETA 工坊页：https://steamcommunity.com/sharedfiles/filedetails/?id=3615135168
- SuBuffPotion 工坊页：https://steamcommunity.com/sharedfiles/filedetails/?id=3648911095
