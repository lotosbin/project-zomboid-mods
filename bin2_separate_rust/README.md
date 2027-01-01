# ZBSeparateRust

把 `zombie.iso.IsoMovingObject.separate()` 的几何判定搬进原生 Rust 内核的
Project Zomboid 模组（Build 42）。

## 为什么是这个方法

对 B42.21 的 `projectzomboid.jar` 做 `javap -p -c` 反汇编的结论：

| 方法 | 调用者 | 频率 |
| --- | --- | --- |
| `IsoMovingObject.separate()` | `IsoZombie.updateInternal()` | 每僵尸每帧 |

`separate()` 是 9 个格子 × 每格移动物体的嵌套循环，是碰撞判定的主要开销点。

## 但纯几何才是搬不动的部分

`javap` 统计出的 vanilla `separate()` 内部调用：

```
getNextX        ×3      tryCastTo        ×6
getNextY        ×3      getZ             ×2
getLength       ×1 (sqrt)   angleBetween  ×1 (acos)
getWidth        ×1
```

**热的是 Java 虚方法读对象状态，不是算术。** 纯浮点运算只有一次 sqrt 和一次 acos。

所以本模组的设计是：

- **拍平**（读对象状态）留在 Java —— 这是最贵的一步，必须留在有对象的地方；
- **几何判定**（算）搬到 Rust —— 一批候选一次 FFI 调用，边界跨越从 N 次降到 1 次；
- **游戏状态副作用**（`AddContact` / `collideWith` / 长矛冲刺事件）留在 Java。

## 一致性保证

Rust 侧的判定与 vanilla **逐位一致**，不是"数学上等价"：

- `Vector2.getLength()` 的平方和是 f32，sqrt 走 f64（`f2d` → `sqrt` → `d2f`）；
- `Vector2.normalize()` 的 `PZMath.equal(lenSq, 1e-5, 1e-5)` 特判分支被完整复刻；
- vanilla 的分支结构（`AddContact` 会 `return` **整个方法**、载具走跳过、
  碰撞阈值是 `len < twidth` 而非 `twidth + range`）逐条对照字节码实现。

验证方式：`test/run_differential_test.sh` 用固定种子跑 30 万组随机输入，
把 Java 侧独立重写的 vanilla 公式与 Rust 实现逐位比对。

## 目录

```
rust/src/separate.rs      几何内核（纯函数，逐位对齐 vanilla）
rust/src/lib.rs           C ABI 导出层（批量接口，位掩码传类型标志）
Contents/mods/.../src/    ZombieBuddy 补丁 + FFM 桥接
test/run_differential_test.sh   30 万组差分回放
test/run_delegation_test.sh    验证补丁机制（advice + skipOn）
test/run_real_patch_test.sh    验证补丁挂到真的游戏类上
```

## 构建

```bash
./build.sh            # 编译 Rust cdylib + Java jar
./test/run_differential_test.sh
./test/run_delegation_test.sh
./test/run_real_patch_test.sh
```

需要 JDK 25（游戏自带 JRE 是 25.0.5，`javac` 必须 >= 25 才能读游戏字节码）。

## 跨平台

仓库里带的是 **macOS arm64** 的 `zbseparaterust.dylib`（当前开发机的架构）。
其它平台需要自己构建：

```bash
# Linux x64
rustup target add x86_64-unknown-linux-gnu
cargo build --release --target x86_64-unknown-linux-gnu
# 产物：rust/target/x86_64-unknown-linux-gnu/release/libzbseparaterust.so

# Windows x64
rustup target add x86_64-pc-windows-msvc
cargo build --release --target x86_64-pc-windows-msvc
# 产物：.../release/zbseparaterust.dll
```

然后把产物改名为**无 `lib` 前缀**（`SymbolLookup.libraryLookup` 按名字找文件），
放进 `Contents/mods/ZBSeparateRust/<版本>/media/java/client/`。

没放对应平台的库时，补丁会自动放行原方法，行为与不装模组完全一致。

## 回退

Rust 库加载失败、候选数超过批量上限、或任何异常发生时，补丁返回 `false`，
原方法照常执行，游戏行为与 vanilla 完全一致。
