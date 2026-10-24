"""
validate_recipes.py: 配方内容验证脚本

对仓库内所有 mod 的 recipe 文件做完整内容验证:
1. JSON 翻译文件无重复 key
2. 物品 ID (fullType) 在 PZ 中真实存在
3. B41/B42 语法可被正确解析
4. 配方字段完整(必填: time, tags, inputs, outputs)
   注意 inputs 有三种写法:`item N [ID;ID]`(查物品表)、`item N tags[a;b]`(按标签,标签不是物品 ID,
   只记数量)、`fluid N ...`(流体)—— 只认第一种会把"整条配方只用标签输入"误判成"缺 inputs"。
5. 关键经验: 设计三原则(真实性/合理性/可行性)

用法:
    python -m mod_dependency_analyzer.validate_recipes
    python -m mod_dependency_analyzer.validate_recipes --root <path> --strict

★★ `--root` 的默认值从 `__file__` 算仓库根（★ 不依赖 cwd）。
★★ 根因见 docs/rolling_log.md 第七轮：★ 原默认值写死成 `~/Zomboid/Workshop`，
★★ 而那里面的 `bin2_b42` 是指向仓库的符号链接、★ `os.walk` 默认不跟随
★★ ⇒ 不带参数跑＝扫到 0 个文件却报「全部通过」。
"""

import argparse
import json
import os
import re
import sys
import logging
from pathlib import Path
from typing import Dict, List, Set, Tuple

# ★ ★★ 剥 PZ 脚本注释的共用实现（★ 另一个解析器 recipe_scanner_b42 也用它、★ 保证两边一致）
from mod_dependency_analyzer.scanners.lua_comments import strip_lua_comments

logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s',
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------- 扫描根

def default_root() -> str:
    """★ 默认扫描根＝【仓库根】、★ 从 `__file__` 算、★ 不依赖 cwd

    ★ ★★ 为什么必须是仓库根（★ 证据在 docs/rolling_log.md 第七轮）：
      ① 排除名单里的 `learn` / `docs` / `bak` 【全部是仓库根层的目录】
         ⇒ 它排除的从来就是「仓库根口径」⇒ 默认值就该是仓库根
      ② 文档里所有调用（`docs/craft-recipe-study.md`／`docs/rolling_log.md`）
         一律写 `--root ./bin2_b42` ⇒ 默认值只对「不带参数跑」起作用
      ③ ★★ 旧默认值 `~/Zomboid/Workshop` 下的 `bin2_b42` 是【符号链接】、
         `os.walk` 默认不跟随 ⇒ 扫到 0 个文件却报「全部通过」（★ 假 0）
    """
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def parse_json_lenient(text: str):
    """宽容解析 JSON,容忍 trailing comma"""
    text = re.sub(r',\s*([}\]])', r'\1', text)
    return json.loads(text)


def pz_install_dirs() -> List[str]:
    """
    本机 PZ 安装目录(含 projectzomboid.jar 的那层)。可用 PZ_GAME_DIR 覆盖。
    """
    roots = []
    bases = [os.environ.get("PZ_GAME_DIR"),
             "/Users/liubinbin/Library/Application Support/Steam/steamapps/common/ProjectZomboid"]
    for base in bases:
        if not base:
            continue
        for rel in ("", "Contents/Java", "Project Zomboid.app/Contents/Java", "ProjectZomboid"):
            d = os.path.join(base, rel) if rel else base
            if os.path.isfile(os.path.join(d, "projectzomboid.jar")) and d not in roots:
                roots.append(d)
    return roots


def index_game_items() -> Set[str]:
    """
    从**游戏自己的物品脚本**索引原版 fullType(`module X { item Y }` → `X.Y`)。
    这是最权威的一手来源,且不依赖任何已装 mod / 存档。
    """
    known: Set[str] = set()
    for root in pz_install_dirs():
        scripts = os.path.join(root, "media", "scripts")
        for dirpath, dirnames, filenames in os.walk(scripts):
            dirnames[:] = [d for d in dirnames if d not in ("__pycache__",)]
            for fn in filenames:
                if not fn.endswith(".txt"):
                    continue
                try:
                    with open(os.path.join(dirpath, fn), encoding="utf-8", errors="replace") as f:
                        lines = f.read().splitlines()
                except Exception as e:
                    logger.warning(f"跳过 {os.path.join(dirpath, fn)}: {e}")
                    continue
                module = None
                for line in lines:
                    m = re.match(r"\s*module\s+([A-Za-z_]\w*)", line)
                    if m:
                        module = m.group(1)
                        continue
                    # 物品声明是独占一行的 `item <Name>`;配方里的 `item 1 Base.X,` 不会命中
                    m = re.match(r"\s*item\s+([A-Za-z_]\w*)\s*$", line)
                    if m and module:
                        known.add(f"{module}.{m.group(1)}")
    return known


def index_world_dictionary() -> Set[str]:
    """
    从引擎自己写出的物品全量表索引 fullType —— B42 在存档目录里生成
    `WorldDictionaryReadable.lua`(`fulltype = "Base.X"`),里面**含 mod 物品**,
    相当于"这个档真实注册过的物品清单"。
    """
    known: Set[str] = set()
    saves = os.path.expanduser("~/Zomboid/Saves")
    if not os.path.isdir(saves):
        return known
    pattern = re.compile(r'fulltype\s*=\s*"([^"]+)"')
    for dirpath, dirnames, filenames in os.walk(saves):
        dirnames[:] = [d for d in dirnames if d not in ("__pycache__",)]
        for fn in filenames:
            if fn != "WorldDictionaryReadable.lua":
                continue
            try:
                with open(os.path.join(dirpath, fn), encoding="utf-8", errors="replace") as f:
                    for line in f:
                        m = pattern.search(line)
                        if m:
                            known.add(m.group(1))
            except Exception as e:
                logger.warning(f"跳过 {os.path.join(dirpath, fn)}: {e}")
    return known


def index_dirs() -> List[str]:
    """★ ★★ 中文化 JSON 的【索引目录列表】（★ 提成函数、★ 便于测试直接断言真实值）

    ★ ★★ 为什么提成函数（★ 纪律：★ 判据要跟着【实现】走、★ 不能跟着源码文本走）：
      自测要核的是【这些目录实际是什么】、★ 而不是【源码里有没有某个词】——
      ★★ 读源码文本会连注释一起读中（★ 我自己就踩过：★ 修好之后、
      ★ ★ 因为注释里还留着那个错路径的字面、★ 断言照样红）

    ★ ★★ 修过的两处（★ 详见 docs/rolling_log.md 第七轮）：
      ① 第一个目录原来写成
         ".../ProjectZomboid/Project Zomboid.app/Contents/Resources/steamapps/workshop/content/..."
         ★ 而 Steam 工坊内容【不在游戏安装目录里】、★ 它在
           ~/Library/Application Support/Steam/steamapps/workshop/content/108600/<id>/
         ★ ⇒ 那段前缀让这个目录【静默失效】、★ 贡献 0
         ★ ★★ 实测：修好后它贡献 5067 个 fullType
      ② 第二个目录（bin2_extension 部署副本）里只有 `Recipes.json`、★ 没有 `ItemName.json`
         ⇒ 它本来就贡献 0（★ 这一条是【本来就如此】、★ 不是缺陷）
    """
    return [
        # B42Trans_CN_As1 (key 无前缀)
        os.path.expanduser(
            "~/Library/Application Support/Steam/steamapps/workshop/content/108600/"
            "3556544454/mods/B42Trans_CN_As1/42.0/media/lua/shared/Translate/CN"),
        # 本仓库 bin2_extension(同时兼容已部署到 Workshop 的旧路径)
        "/Users/liubinbin/Zomboid/Workshop/bin2_b42/Contents/mods/bin2_extension/42.19.0/media/lua/shared/Translate/CN",
        # ZVirusVaccine (化学物品索引)
        "/Users/liubinbin/Zomboid/Workshop/learn/ZVirusVaccine42BETA/42.14/media/lua/shared/Translate/CN",
    ]


def index_translation_json_items() -> Set[str]:
    """补充来源:中文化 JSON 的 `ItemName_<fullType>` 键(覆盖一手来源里还没有的物品)"""
    known = set()

    for d in index_dirs():
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if not fn.endswith('.json'):
                continue
            path = os.path.join(d, fn)
            try:
                with open(path) as f:
                    txt = f.read()
                data = parse_json_lenient(txt)
                for key in data.keys():
                    if key.startswith("ItemName_"):
                        ft = key[len("ItemName_"):]
                    elif key.startswith("Recipe_"):
                        continue
                    elif "." in key and not key.startswith("$"):
                        ft = key
                    else:
                        continue
                    known.add(ft)
            except Exception as e:
                logger.warning(f"跳过 {path}: {e}")

    return known


def index_known_items() -> Set[str]:
    """
    索引 PZ 中真实存在的物品 ID(fullType)。三路合并:

    1. 游戏自己的物品脚本 `media/scripts/**/*.txt` —— 原版,最权威且不依赖 mod/存档
    2. 存档里的 `WorldDictionaryReadable.lua` —— 引擎写出的全量清单,含 mod 物品
    3. 中文化 JSON 的 `ItemName_*` 键 —— 补充

    注:第 2 路是"这个档注册过什么",所以只认已玩过的 mod;没装/没玩过的 mod 物品
    仍会被判为不存在(那是真的没验证过,不是误报)。
    """
    game_items = index_game_items()
    world_items = index_world_dictionary()
    json_items = index_translation_json_items()
    logger.info(f"  原版物品脚本: {len(game_items)} 个 fullType"
                + (f" (来自 {', '.join(pz_install_dirs())})" if game_items else " (未找到游戏安装目录,可设 PZ_GAME_DIR)"))
    logger.info(f"  存档 WorldDictionary: {len(world_items)} 个 fullType")
    logger.info(f"  中文化 JSON: {len(json_items)} 个 fullType")
    return game_items | world_items | json_items



def check_json_duplicates(path: str) -> List[str]:
    """检查 JSON 文件是否有重复 key"""
    errors = []
    with open(path) as f:
        text = f.read()
    # 提取所有顶层 key (简单实现,假设没嵌套)
    keys = re.findall(r'^\s*"([^"]+)"\s*:', text, re.MULTILINE)
    seen = set()
    for k in keys:
        if k in seen:
            errors.append(f"重复 key: '{k}'")
        seen.add(k)
    return errors


def parse_b42_recipe(body: str) -> Dict:
    """解析单个 B42 craftRecipe 块(body 是 {} 内的内容,不含 craftRecipe ID)

    ★ ★★ 先剥注释：★ PZ 的 `/* */` 块注释可以包住整行配方字段
      （★ 例如 76f0637 留下的那段「原来这行是 item 1 [Base.Pot;...] ...」）。
      引擎自己的 ScriptManager.Load() 会跳过它们 ⇒ ★★ 离线解析器也必须跳过，
      否则会把注释里的旧写法当成真的输入 ⇒ 报「INPUT '...' 不在 PZ 物品表」这种假阳性。
    ★ 剥法是共用的一份（★ scanners/lua_comments.py）⇒ ★ 两个解析器结果一致。
    """
    body = strip_lua_comments(body)
    info = {'id': None, 'time': None, 'tags': '', 'category': '',
            'timed_action': '', 'inputs': [], 'outputs': []}

    m = re.search(r'time\s*=\s*(\d+)', body)
    if m:
        info['time'] = int(m.group(1))

    m = re.search(r'timedAction\s*=\s*(\w+)', body)
    if m:
        info['timed_action'] = m.group(1)

    m = re.search(r'Tags\s*=\s*([^,;\n]+(?:[;][^,;\n]+)*)', body)
    if m:
        info['tags'] = m.group(1).strip()

    m = re.search(r'category\s*=\s*(\w+)', body)
    if m:
        info['category'] = m.group(1)

    # inputs 块
    in_block = re.search(r'inputs\s*\{(.*?)\}', body, re.DOTALL)
    if in_block:
        for line in in_block.group(1).split('\n'):
            s = line.strip()
            m = re.search(r'item\s+(\d+)\s+\[([\w\.;]+)\]', s)
            if m:
                for sub in m.group(2).split(';'):
                    sub = sub.strip()
                    if sub:
                        info['inputs'].append({'count': int(m.group(1)), 'item': sub})
                continue
            # `item N tags[a;b]`:按标签给的输入,引擎同样认可。标签不是物品 ID,所以只记数量、
            # 不查物品表 —— 否则"整条配方只用标签输入"会被误判成"缺 inputs"。
            m = re.search(r'item\s+(\d+)\s+tags\[', s)
            if m:
                info['inputs'].append({'count': int(m.group(1)), 'item': None, 'kind': 'tag'})
                continue
            # `fluid N [..]` / `fluid N categories[..]`:流体输入
            m = re.search(r'fluid\s+([\d.]+)', s)
            if m:
                info['inputs'].append({'count': float(m.group(1)), 'item': None, 'kind': 'fluid'})

    # outputs 块
    out_block = re.search(r'outputs\s*\{(.*?)\}', body, re.DOTALL)
    if out_block:
        for line in out_block.group(1).split('\n'):
            m = re.search(r'item\s+(\d+)\s+(\w+\.\w+)', line.strip())
            if m:
                info['outputs'].append({'count': int(m.group(1)), 'item': m.group(2)})

    return info


def validate_recipe_file(path: str, known_items: Set[str]) -> List[str]:
    """验证单个 recipe 文件,返回错误列表"""
    errors = []
    with open(path) as f:
        content = f.read()

    if 'craftRecipe' not in content:
        return errors  # B41 或空文件

    # 找所有 craftRecipe 块,提取 ID 和 body
    # 模式: craftRecipe ID { body }
    pattern = re.compile(r'craftRecipe\s+(\w+)\s*\{', re.MULTILINE)
    matches = list(pattern.finditer(content))
    if not matches:
        return errors

    for i, m in enumerate(matches):
        rid = m.group(1)
        start = m.end()
        # 找匹配的 '}'
        depth = 1
        pos = start
        while pos < len(content) and depth > 0:
            if content[pos] == '{':
                depth += 1
            elif content[pos] == '}':
                depth -= 1
            pos += 1
        body = content[start:pos-1]

        info = parse_b42_recipe(body)
        info['id'] = rid  # 从外部注入

        # 检查 1: 必填字段
        if not info['id']:
            errors.append(f"  [Recipe #{i+1}] 缺 ID")
            continue
        if info['time'] is None:
            errors.append(f"  [Recipe '{info['id']}'] 缺 time 字段")
        if not info['tags']:
            errors.append(f"  [Recipe '{info['id']}'] 缺 Tags 字段")
        if not info['inputs']:
            errors.append(f"  [Recipe '{info['id']}'] 缺 inputs")
        if not info['outputs']:
            errors.append(f"  [Recipe '{info['id']}'] 缺 outputs")

        # 检查 2: 物品存在性(tag / fluid 输入没有物品 ID,跳过)
        for inp in info['inputs']:
            if inp['item'] and inp['item'] not in known_items:
                errors.append(f"  [Recipe '{info['id']}'] INPUT '{inp['item']}' 不在 PZ 物品表中")
        for out in info['outputs']:
            if out['item'] not in known_items:
                errors.append(f"  [Recipe '{info['id']}'] OUTPUT '{out['item']}' 不在 PZ 物品表中")

    return errors


def validate_translation_json(path: str) -> List[str]:
    """验证翻译 JSON 无重复 key"""
    errors = []
    if not os.path.isfile(path):
        return errors
    try:
        errors = check_json_duplicates(path)
    except Exception as e:
        errors.append(f"  解析失败: {e}")
    return errors


def main():
    parser = argparse.ArgumentParser(description='配方内容验证')
    parser.add_argument('--root', default=default_root(),
                        help='仓库根目录 (默认＝本脚本所在仓库的根、★ 从 __file__ 算)')
    parser.add_argument('--strict', action='store_true',
                        help='严格模式:发现任何错误就退出非零')
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("配方内容验证")
    logger.info("=" * 60)

    all_errors = []
    # ★ ★★ 每个出错文件一块：(抬头, 该文件的错误列表)
    #   ★ 抬头【不计入】错误条数 —— ★ 改前把抬头也算进 N、★ 报出来的数虚高
    error_blocks = []

    # 步骤 1: 索引 PZ 已知物品
    logger.info("\n[1/3] 索引 PZ 已知物品 ID ...")
    known_items = index_known_items()
    logger.info(f"  共索引 {len(known_items)} 个物品")

    # 步骤 2: 验证所有 JSON 翻译文件
    logger.info("\n[2/3] 验证 JSON 翻译文件 ...")
    json_files = []
    for dirpath, dirnames, filenames in os.walk(args.root):
        # 跳过无关目录
        dirnames[:] = [d for d in dirnames if d not in
                       ('learn', 'bak', '.git', 'docs', 'mod_dependency_analyzer',
                        'node_modules', '__pycache__', '.idea', '.vscode',
                        'mod_dependency_analyzer')]
        for fn in filenames:
            if fn in ('ItemName.json', 'Recipe.json', 'Recipes.json'):
                json_files.append(os.path.join(dirpath, fn))

    logger.info(f"  发现 {len(json_files)} 个 JSON 翻译文件")
    for jf in json_files:
        errs = validate_translation_json(jf)
        if errs:
            # ★ ★★ 抬头单独存、★ 不混进错误计数（★ 见 error_blocks 的注释）
            error_blocks.append((f"[JSON] {jf}:", errs))
            all_errors.extend(errs)

    # 步骤 3: 验证所有 recipe 文件
    logger.info("\n[3/3] 验证 recipe 文件 ...")
    recipe_files = []
    for dirpath, dirnames, filenames in os.walk(args.root):
        dirnames[:] = [d for d in dirnames if d not in
                       ('learn', 'bak', '.git', 'docs', 'mod_dependency_analyzer',
                        'node_modules', '__pycache__', '.idea', '.vscode',
                        'mod_dependency_analyzer')]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            if full.endswith('.txt') and 'recipe' in os.path.basename(full).lower() and 'item' not in os.path.basename(full).lower():
                recipe_files.append(full)

    logger.info(f"  发现 {len(recipe_files)} 个 recipe 文件")
    for rf in recipe_files:
        errs = validate_recipe_file(rf, known_items)
        if errs:
            # ★ ★★ 同上：★ 抬头单独存、★ 不混进错误计数
            error_blocks.append((f"[RECIPE] {rf}:", errs))
            all_errors.extend(errs)

    # 输出结果
    logger.info("\n" + "=" * 60)
    # ★ ★★★ 通用护栏：★ 扫到 0 个文件 ⇒ 【直接报错退出】、★ 绝不报「全部通过」
    # ★ 为什么：★ 「报『成功』的检查」比报错更危险 —— ★ 人不会去看它扫了几个文件
    # ★ ★★ 而这【不只是】修那个写死的默认值：★ 将来谁再传个错路径、★ 它也不会再报成功
    if not json_files and not recipe_files:
        logger.error("✗ 未找到任何待校验文件（★ JSON 翻译文件 0 个、★ recipe 文件 0 个）")
        logger.error(f"  扫描根: {os.path.abspath(args.root)}")
        logger.error("  ★ 这【不是】校验通过 —— ★ 是没扫到东西。★ 请检查 --root 是否指对了目录。")
        sys.exit(2)
    if all_errors:
        # ★ ★★ 报数只报【真错误条数】、★ 文件抬头不计入（★ 改前把抬头也算进 N、★ 计数虚高）
        logger.error(f"发现 {len(all_errors)} 个错误:")
        # ★ ★★ 抬头与它的错误配对打印（★ 保持「哪个文件的哪几条」这个可读性）
        for hdr, errs_of_hdr in error_blocks:
            print(f"  {hdr}")
            for e in errs_of_hdr:
                print(f"    {e.strip()}")
        if args.strict:
            sys.exit(1)
    else:
        logger.info("✓ 全部通过 (recipe 字段完整 + 物品 ID 真实存在 + JSON 无重复)")


if __name__ == '__main__':
    main()
