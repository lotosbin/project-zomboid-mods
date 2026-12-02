# 开发日志 - 2026-12-02

## 课题：新建工坊物品 bin2_ZVirusVaccine42BETA_S

### 任务背景

用户要求创建一个桥接模组，让「僵尸病毒疫苗」（ZVirusVaccine42BETA，工坊 [3615135168](https://steamcommunity.com/sharedfiles/filedetails/?id=3615135168)）的实验室体系可以合成「药剂buff」（SuBuffPotion，工坊 [3648911095](https://steamcommunity.com/sharedfiles/filedetails/?id=3648911095)）的 17 种药剂。

### 一、桥接机制

**关键发现**：ZVirusVaccine 在 `media/registries.lua` 里用 `ItemTag.register(...)` 注册工位标签（如 `ZVirusVaccine42BETA:ChemistrySet`），工位实体（`entity_LabChemistrySet.txt`）通过 `component CraftBench { Recipes = ZVirusVaccine42BETA:ChemistrySet, }` 收集这些标签。任何第三方模组只要在 `craftRecipe` 里打同样的 `Tags`，配方就会出现在对应工位的制作菜单里——不需要修改上游任何文件。

```txt
-- entity_LabChemistrySet.txt（上游）
component CraftBench
{
    Recipes = ZVirusVaccine42BETA:ChemistrySet,
}
```

```txt
-- 本模组的配方（桥接侧）
craftRecipe SuChemNoxVaccine
{
    Tags = ZVirusVaccine42BETA:ChemistrySet,
    ...
}
```

### 二、关键决策

| 问题 | 决策 | 理由 |
|---|---|---|
| 需不需要改上游文件 | 不需要 | Tags 机制完全解耦，纯脚本桥接 |
| 解锁方式 | NeedToBeLearn = False | 上游的研究书用 `LearnedRecipes` 字段，写在物品定义里，第三方无法追加配方到书里；用材料难度当门槛（实验室原料链条本身很长） |
| 分类 category | 化学台用 `Chemistry`，工作台用 `Medical` | 游戏本体 CN 翻译 `IGUI_CraftingCategories_Medical` = "医疗"；ZVirusVaccine 自己的 Chemistry 翻译为 "化学制品"（来自 `IGUI_CraftCategory_Chemistry`，非标准键）——但游戏的拼接逻辑（`ISWidgetRecipeCategories.lua:100`）走 `IGUI_CraftingCategories_` 前缀，所以 Chemistry 和 Medical 在中文下都能正常显示 |
| 覆盖范围 | 17 种药剂，不含 3 个急救包 | 急救包的制作逻辑通过 `OnCreate = onUseEmergencyKit` Lua 回调执行，配方本身只是触发入口，不额外合成；药剂物品才是本模组的目标 |

### 三、配方清单

**化学实验台（`ZVirusVaccine42BETA:ChemistrySet`）**

| 配方 id | 产出 | 核心原料 | 技能 |
|---|---|---|---|
| SuChemVirucideSolution | 病毒抑制剂 | 次氯酸钠烧瓶 + 双氧水烧瓶 + 注射器 | Doctor:4 |
| SuChemNoxVaccine | 诺克斯病毒疫苗 | 抗体试管 + 白细胞烧瓶 + 纯水烧瓶 + 注射器 | Doctor:5 |
| SuChemGrowthFactorSerum | 组织生长因子 | 抗体试管 + 血浆烧瓶 + 注射器 | Doctor:4 |
| SuChemBrainSedative | 脑脊液镇静剂 | CmpSyringeWithBrainFluidLow + 纯水烧瓶 | Doctor:4 |
| SuChemSteroidTincture | 类固醇药剂 | 硫酸铵烧瓶 + 双氧水烧瓶 + PillsBeta | Doctor:4 |
| SuChemFrenzyInject | 狂暴针剂 | 双氧水烧瓶 + AlcoholRippedSheets×2 + PillsAntiDep + 注射器 | Doctor:3 |
| SuChemSymbiosisSerum | 病毒共生血清 | 感染血试管 + MatInfectedBlood + AlcoholRippedSheets + 注射器 | Doctor:5 |

**实验室工作台（`ZVirusVaccine42BETA:Workbench`）**

| 配方 id | 产出 | 核心原料 | 技能 |
|---|---|---|---|
| SuWorkEpinephrine | 肾上腺素 | Pills×2 + AlcoholRippedSheets + PillsAntiDep | Doctor:2 |
| SuWorkEphedrine | 麻黄素 | PillsAntiDep + AlcoholRippedSheets×2 + PillsBeta | Doctor:2 |
| SuWorkOpioidTincture | 吗啡注射剂 | PillsSleepingTablets×2 + AlcoholRippedSheets×2 + AlcoholBandage | Doctor:3 |
| SuWorkCaffeineShot | 咖啡因注射剂 | Pills + PillsVitamins + AlcoholRippedSheets | Doctor:1 |
| SuWorkTaurineDrink | 牛磺酸补充剂 | Pills + PillsVitamins×2 + AlcoholRippedSheets | Doctor:1 |
| SuWorkGabaSupplement | γ-氨基丁酸 | PillsSleepingTablets + AlcoholRippedSheets + Disinfectant | Doctor:2 |
| SuWorkZomStopCapsule | 僵立停（单粒）| PillsBeta + PillsSleepingTablets + AlcoholRippedSheets | Doctor:3 |
| SuWorkZomStopDose | 僵立停（整份）| PillsBeta×2 + PillsSleepingTablets×2 + AlcoholRippedSheets×2 | Doctor:4 |
| SuWorkAntidote | 吗丁啉 | Disinfectant + PillsSleepingTablets + AlcoholRippedSheets×2 | Doctor:2 |
| SuWorkColdMedicine | 速效感冒药 | Pills×2 + AlcoholRippedSheets×2 + AlcoholBandage | Doctor:2 |

### 四、交付物

```
bin2_ZVirusVaccine42BETA_S/
├── workshop.txt
├── preview.png                       # 256×256 PNG，11900 B
├── changelog.txt
└── Contents/mods/bin2_ZVirusVaccine42BETA_S/42/
    ├── mod.info
    ├── Changelog.txt                 # ALERT_CONFIG 格式
    ├── poster.png                    # 512×512 PNG，27397 B
    └── media/
        ├── scripts/recipes_SuBuffPotionLab.txt
        └── lua/shared/Translate/{CN,EN}/{Recipes.json,Tooltip.json}
```

工具：
- `tools/make_images.py`：Pillow 生成并校验预览图
- `tools/verify_recipes.py`：配方表自检（括号 / 字段 / 物品 id / 翻译覆盖 / workshop.txt 大小）

### 五、过程中被修掉的真实缺陷

**1. extract_item_refs 漏解析多物品行**

SuBuffPotion 配方里用了 `[Base.AlcoholRippedSheets;Base.AlcoholBandage]`（单括号内分号分隔两个物品）。朴素的 `re.findall(r"\[([\w.]+)\]")` 只取第一个。修法：单独实现 `extract_item_refs`，对括号内容按 `;` 和 `,` 拆分。

**2. verify_recipes.py 的 vanilla 物品池只看上游模组配方**

SuBuffPotion 自身的配方里没有用到 `AlcoholRippedSheets`（它用 `[Base.AlcoholRippedSheets;Base.AlcoholBandage]` 合并），所以 vanilla 池里不含这个名字。修法：扫游戏本体 `generated/items/*.txt` 里的 `item <Name>` 行作为权威白名单（实测 `AlcoholRippedSheets` 在 `normal.txt:8055`）。

**3. 分类键两套风格的潜在混淆**

ZVirusVaccine 自己的 CN 翻译里写了 `IGUI_CraftCategory_Chemistry`（旧式单数），游戏本体用的是 `IGUI_CraftingCategories_<X>`（新式复数，Lua 拼接）。确认游戏实际显示的分类名走 `ISWidgetRecipeCategories.lua:100` 的拼接路径，所以两套都能显示，`category = Chemistry` 和 `category = Medical` 均可用。

### 六、未验证与已知风险

- **未在游戏内实测**：本机有游戏本体（jar + 资源），但 `media/scripts` 目录为空，无法在游戏里加载测试
- **NeedToBeLearn=False 是否合适**：有玩家可能认为应该需要研究书解锁；目前材料本身（抗体、白细胞等）已构成隐性门槛
- **workshop.txt 暂 visibility=private**，上传后需手动回填 id 并改为 public
- **模组间兼容性未测**：同时启用多个依赖 ZVirusVaccine42BETA:ChemistrySet 的桥接模组是否会冲突，未知

### 七、经验沉淀

1. **P·Z 工位标签是开放扩展点**：`registries.lua` + `CraftBench.Recipes` 是官方提供的第三方扩展机制，不用 fork，不用改上游，桥接成本极低。
2. **上游液体容器的匹配方式**：PZ B42 的液体 craftRecipe 输入需要 `item 1 [容器] mode:destroy flags[IsFull],` + `-fluid 0.2 [液体名],` 成对写——容器行用 `flags[IsFull]` 匹配装满的烧瓶，流体行指定消耗量。这是上游 `ChmMixFlask*` 配方的标准写法，本模组沿用。
3. **自检脚本要覆盖游戏本体**：只依赖上游模组文件作为 vanilla 白名单是不完整的；游戏本体 `generated/items/*.txt` 才是最权威的物品 id 来源。

### 参考链接

- ZVirusVaccine42BETA 工坊页：https://steamcommunity.com/sharedfiles/filedetails/?id=3615135168
- SuBuffPotion 工坊页：https://steamcommunity.com/sharedfiles/filedetails/?id=3648911095
- PZ B42 craftRecipe 语法笔记（本仓库）：`docs/craft-recipe-study.md`
- 工坊物品发布 SOP（本仓库）：`workshop_create.sop.md`
- ISWidgetRecipeCategories.lua（游戏本体，分类名拼接逻辑）：`media/lua/client/Entity/ISUI/CraftRecipe/ISWidgetRecipeCategories.lua:100`
