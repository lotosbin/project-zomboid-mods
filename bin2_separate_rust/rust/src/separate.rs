//! `zombie.iso.IsoMovingObject.separate()` 的几何内核（Rust 实现）。
//!
//! # 为什么只搬这一段
//!
//! 对 B42.21 的 `projectzomboid.jar` 做 `javap -p -c` 反汇编后可以确认：
//! vanilla `separate()` 里几乎没有纯算术，热的是 **Java 虚方法读对象状态**
//! （`getNextX`×3、`getNextY`×3、`getZ`×2、`tryCastTo`×6、`getWidth`），
//! 纯浮点运算只有一次 sqrt（`Vector2.getLength`）和一次 acos（`Vector2.angleBetween`）。
//!
//! 所以把整个方法体翻译成 Rust 是没有意义的：最贵的那一步（从对象里读状态）
//! 必须留在 Java 里，数据要先拍平成数组才能交给 Rust，而拍平本身已经付了钱。
//!
//! 本模块只负责**拍平之后**的那一段纯几何：距离、Z 轴早退、宽高阈值、
//! 以及分支选择。分支选择也在这里，因为判定纯依赖几何量。
//!
//! # 浮点语义
//!
//! 每个运算都逐位对齐 vanilla 的字节码，不是"数学上等价"而是
//! "IEEE-754 下结果相同"：
//!
//! * `Vector2.getLength()` = `sqrt(x*x + y*y)`，中间量先 `f2d` 再 `sqrt` 再 `d2f`，
//!   Rust 侧用 `f64::sqrt` 再 `as f32` 复刻同一条路径。
//! * `Vector2.normalize()` 用 `PZMath.equal(lenSq, 1.0E-5f, 1.0E-5f)`，
//!   即 `abs(1e-5 - lenSq) < 1e-5` 时直接返回 1.0f（不动 x/y），
//!   `lenSq == 0` 时把 x/y 置 0 并返回 0。这两个分支都要复刻。
//! * `Vector2.setLength(L)` = 先 `normalize()` 再 `x *= L; y *= L`。
//!
//! # 分支语义（javap 偏移 334..491）
//!
//! vanilla 的分支结构比较绕，这里严格按字节码复刻：
//!
//! * **AddContact 路径**：当 `self` 不是角色，或 `other` 既不是角色也不是载具时进入。
//!   如果 `len < twidth` 就调 `AddContact`，然后**整个方法直接 return**
//!   （偏移 368 的 `return` 在方法体里，不是 `goto` 循环）。
//!   即使没调 `AddContact`，也会 return，不再处理后续候选。
//! * **载具路径**：`self` 是角色、`other` 是载具时，直接跳过这个候选（偏移 369..374）。
//! * **碰撞路径**：`self` 和 `other` 都是角色时，`len < twidth` 才碰撞（偏移 486..491）。
//!   注意阈值是 `twidth`，**不是** `twidth + maxWeaponRange`。
//!   武器射程只用来门控"长矛冲刺"检查（偏移 390..398），
//!   那段有副作用，留在 Java 侧处理。
//!
//! 任何一处不一致都会让"碰撞结果"与 vanilla 不同，在多人联机里表现为
//! 玩家与僵尸的穿插位置漂移，所以这里宁可啰嗦也不省略。

/// 与 vanilla `zombie.iso.Vector2` 等价的一个二维向量。
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Vec2 {
    pub x: f32,
    pub y: f32,
}

impl Vec2 {
    #[inline]
    pub fn new(x: f32, y: f32) -> Self {
        Vec2 { x, y }
    }

    /// 等价于 `Vector2.getLength()`。
    ///
    /// 字节码：`x*x + y*y` → `f2d` → `Math.sqrt(double)` → `d2f`。
    /// 注意平方和本身是 f32 运算，只有 sqrt 那一步升到 f64。
    #[inline]
    pub fn length(&self) -> f32 {
        let len_sq = self.x * self.x + self.y * self.y;
        (len_sq as f64).sqrt() as f32
    }

    /// 等价于 `Vector2.getLengthSquared()`（f32 平方和，不开根）。
    #[inline]
    pub fn length_squared(&self) -> f32 {
        self.x * self.x + self.y * self.y
    }

    /// 等价于 `Vector2.normalize()`，返回被放大的长度因子。
    ///
    /// 字节码语义：
    /// ```text
    /// lenSq = x*x + y*y
    /// if PZMath.equal(lenSq, 1e-5, 1e-5) return 1.0f   // abs(1e-5 - lenSq) < 1e-5
    /// if lenSq == 0 { x = 0; y = 0; return 0.0f }
    /// len = sqrt(lenSq)                                  // f2d -> sqrt -> d2f
    /// x /= len; y /= len; return len
    /// ```
    ///
    /// `PZMath.equal(a,b,tol)` 是 `abs(b-a) < tol`（注意参数顺序：b-a，不是 a-b）。
    #[inline]
    pub fn normalize(&mut self) -> f32 {
        let len_sq = self.length_squared();

        // PZMath.equal(lenSq, 1.0E-5f, 1.0E-5f) == abs(1e-5 - lenSq) < 1e-5
        if (1.0e-5f32 - len_sq).abs() < 1.0e-5f32 {
            return 1.0f32;
        }

        if len_sq == 0.0f32 {
            self.x = 0.0f32;
            self.y = 0.0f32;
            return 0.0f32;
        }

        let len = (len_sq as f64).sqrt() as f32;
        self.x /= len;
        self.y /= len;
        len
    }

    /// 等价于 `Vector2.setLength(len)`：先归一化，再把分量乘以 `len`。
    #[inline]
    pub fn set_length(&mut self, len: f32) {
        self.normalize();
        self.x *= len;
        self.y *= len;
    }
}

/// 一个参与 `separate()` 碰撞判定的物体，已拍平成纯数据。
#[derive(Clone, Copy, Debug, Default)]
pub struct Body {
    /// 下一帧的 X 坐标（`getNextX()`）。
    pub next_x: f32,
    /// 下一帧的 Y 坐标（`getNextY()`）。
    pub next_y: f32,
    /// 当前 Z 坐标（`getZ()`）。
    pub z: f32,
    /// 碰撞宽度（`getWidth()`，读的是 `width` 字段）。
    pub width: f32,
}

/// `separate()` 里一次碰撞判定的结果。
///
/// 编码与 C ABI 的 `CONTACT_*` 常量一一对应。
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Contact {
    /// 跳过这个候选，继续处理下一个。
    Skip,
    /// 调 `AddContact(self, other)`，然后**整个方法停止**（vanilla 偏移 368 的 return）。
    AddContact,
    /// 不调 `AddContact`，但**整个方法停止**（vanilla 偏移 368 的 return）。
    Stop,
    /// 发生碰撞：推移 + `collideWith`。
    Collide,
    /// `len >= twidth` 但 `len < twidth + maxWeaponRange`，
    /// 需要 Java 侧检查长矛冲刺（那段有副作用，留在 Java）。
    SpearCheck,
}

/// vanilla `separate()` 的几何部分需要知道的上下文。
#[derive(Clone, Copy, Debug)]
pub struct Context {
    /// 自身宽度（`self.getWidth()`）。
    pub self_width: f32,
    /// 自身 Z（`self.getZ()`）。
    pub self_z: f32,
    /// 自身下一帧 X（`self.getNextX()`）。
    pub self_next_x: f32,
    /// 自身下一帧 Y（`self.getNextY()`）。
    pub self_next_y: f32,
    /// 主手武器最大射程；玩家没拿武器时 vanilla 用 0.3f。
    ///
    /// 见 `separate()` 字节码偏移 131..161：`getPrimaryHandItem() instanceof HandWeapon`
    /// 时取 `getMaxRange()`，否则 `ldc 0.3f`。
    pub max_weapon_range: f32,
}

/// 计算 `self` 与 `other` 的接触状态。
///
/// 严格复刻 vanilla `separate()` 的判定顺序（`javap` 偏移 198..491）。
///
/// * `self_is_character`：`self` 是否是 `IsoGameCharacter`（vanilla 的 `thisChr`）。
/// * `other_is_character`：`other` 是否是 `IsoGameCharacter`（vanilla 的 `objChr`）。
/// * `other_is_vehicle`：`other` 是否是 `BaseVehicle`。
#[inline]
pub fn contact(
    ctx: &Context,
    other: &Body,
    self_is_character: bool,
    other_is_character: bool,
    other_is_vehicle: bool,
) -> Contact {
    // Z 轴早退（vanilla 偏移 218..238）。
    let dz = ctx.self_z - other.z;
    if dz < -0.3f32 || dz > 0.3f32 {
        return Contact::Skip;
    }

    let dx = ctx.self_next_x - other.next_x;
    let dy = ctx.self_next_y - other.next_y;
    let dist = Vec2::new(dx, dy).length();

    let twidth = ctx.self_width + other.width;

    // AddContact 路径（vanilla 偏移 334..368）：
    // `thisChr == null` 或 `objChr == null && !(obj instanceof BaseVehicle)`
    // 时进入。无论是否调 AddContact，都会 return 整个方法。
    if !self_is_character || (!other_is_character && !other_is_vehicle) {
        if dist < twidth {
            return Contact::AddContact;
        }
        return Contact::Stop;
    }

    // 碰撞路径（vanilla 偏移 369..491）：
    // `self` 是角色，且 `other` 是角色或载具。
    // 载具（但不是角色）→ 跳过（偏移 369..374）。
    if !other_is_character {
        return Contact::Skip;
    }

    // 双方都是角色。碰撞阈值是 `len < twidth`（偏移 486..491），
    // 不是 `twidth + maxWeaponRange`——武器射程只门控长矛冲刺。
    if dist < twidth {
        return Contact::Collide;
    }

    // `twidth <= len < twidth + maxWeaponRange`：需要检查长矛冲刺（Java 侧有副作用）。
    if dist < twidth + ctx.max_weapon_range {
        return Contact::SpearCheck;
    }

    Contact::Skip
}

/// 计算推移向量：把 `self` 推开，使两者中心距离变成 `twidth`。
///
/// 等价于 vanilla 偏移 1091..1144：
/// ```text
/// if (isPushedByForSeparate(other)) {
///     tempo.setLength((len - twidth) / 8.0f);
///     self.setNextX(self.getNextX() - tempo.x);
///     self.setNextY(self.getNextY() - tempo.y);
/// }
/// ```
///
/// `setLength` 会先归一化再乘，所以 `tempo` 的方向是 `(dx, dy)` 归一化后的方向。
#[inline]
pub fn push_offset(ctx: &Context, other: &Body, twidth: f32, len: f32) -> (f32, f32) {
    let dx = ctx.self_next_x - other.next_x;
    let dy = ctx.self_next_y - other.next_y;
    let mut tempo = Vec2::new(dx, dy);

    let target = (len - twidth) / 8.0f32;
    tempo.set_length(target);

    (ctx.self_next_x - tempo.x, ctx.self_next_y - tempo.y)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// 对齐 vanilla `Vector2.getLength()`：平方和是 f32，sqrt 走 f64。
    #[test]
    fn length_matches_vector2() {
        let v = Vec2::new(3.0f32, 4.0f32);
        let expected = ((3.0f32 * 3.0f32 + 4.0f32 * 4.0f32) as f64).sqrt() as f32;
        assert_eq!(v.length(), expected);
    }

    /// `normalize()` 的 1e-5 特判：lenSq 落在特判区间时原样返回 1.0f，不改分量。
    #[test]
    fn normalize_early_return_branch() {
        // lenSq = 1e-5 恰好命中 equal(1e-5, 1e-5, 1e-5) -> abs(0) < 1e-5
        let mut v = Vec2::new(0.00316227766f32, 0.0f32);
        let before = (v.x, v.y);
        let r = v.normalize();
        assert_eq!(r, 1.0f32);
        assert_eq!((v.x, v.y), before, "命中 1e-5 特判时不应修改分量");
    }

    /// `normalize()` 的零长度分支：x/y 置 0，返回 0。
    #[test]
    fn normalize_zero_branch() {
        let mut v = Vec2::new(0.0f32, 0.0f32);
        let r = v.normalize();
        assert_eq!(r, 0.0f32);
        assert_eq!(v.x, 0.0f32);
        assert_eq!(v.y, 0.0f32);
    }

    /// Z 轴差超过 0.3f 一定跳过。
    #[test]
    fn z_axis_early_exit() {
        let ctx = Context {
            self_width: 0.5,
            self_z: 0.0,
            self_next_x: 0.0,
            self_next_y: 0.0,
            max_weapon_range: 0.3,
        };
        let far = Body {
            next_x: 0.0,
            next_y: 0.0,
            z: 0.5,
            width: 0.5,
        };
        assert_eq!(
            contact(&ctx, &far, true, true, false),
            Contact::Skip,
            "Z 差超过 0.3 必须跳过"
        );
    }

    /// 双方都是角色时，碰撞阈值是 `len < twidth`（不是 twidth + range）。
    #[test]
    fn collide_threshold_is_twidth() {
        let ctx = Context {
            self_width: 0.5,
            self_z: 0.0,
            self_next_x: 0.0,
            self_next_y: 0.0,
            max_weapon_range: 10.0, // 故意放大，证明不参与碰撞阈值
        };
        // twidth = 1.0；距离 0.9 < 1.0 → 碰撞
        let near = Body {
            next_x: 0.9,
            next_y: 0.0,
            z: 0.0,
            width: 0.5,
        };
        assert_eq!(contact(&ctx, &near, true, true, false), Contact::Collide);

        // 距离 1.0，不小于 twidth，但 < twidth + range → SpearCheck
        let edge = Body {
            next_x: 1.0,
            next_y: 0.0,
            ..near
        };
        assert_eq!(contact(&ctx, &edge, true, true, false), Contact::SpearCheck);

        // 距离 1.5 > twidth + range(10)? 不，1.5 < 11，所以还是 SpearCheck
        // 用一个真正超过 range 的：range=10 → twidth+range=11，很难超。
        // 改小 range 来测试 Skip 分支。
        let ctx2 = Context { max_weapon_range: 0.1, ..ctx };
        // twidth+range = 1.1，距离 1.2 > 1.1 → Skip
        let far2 = Body {
            next_x: 1.2,
            next_y: 0.0,
            ..near
        };
        assert_eq!(contact(&ctx2, &far2, true, true, false), Contact::Skip);
    }

    /// 非角色且非载具的 `other` → AddContact 路径（并 Stop）。
    #[test]
    fn non_character_other_adds_contact() {
        let ctx = Context {
            self_width: 0.5,
            self_z: 0.0,
            self_next_x: 0.0,
            self_next_y: 0.0,
            max_weapon_range: 0.3,
        };
        let other = Body {
            next_x: 0.5,
            next_y: 0.0,
            z: 0.0,
            width: 0.5,
        };
        // self 是角色，other 不是角色也不是载具，len=0.5 < twidth=1.0 → AddContact
        assert_eq!(contact(&ctx, &other, true, false, false), Contact::AddContact);
        // len 更大时 → Stop（仍然 Stop 整个方法）
        let farther = Body {
            next_x: 2.0,
            next_y: 0.0,
            ..other
        };
        assert_eq!(contact(&ctx, &farther, true, false, false), Contact::Stop);
    }

    /// `self` 不是角色时，也走 AddContact 路径。
    #[test]
    fn non_character_self_adds_contact() {
        let ctx = Context {
            self_width: 0.5,
            self_z: 0.0,
            self_next_x: 0.0,
            self_next_y: 0.0,
            max_weapon_range: 0.3,
        };
        let other = Body {
            next_x: 0.4,
            next_y: 0.0,
            z: 0.0,
            width: 0.5,
        };
        // self 不是角色 → 即使 other 是角色，也走 AddContact 路径
        assert_eq!(contact(&ctx, &other, false, true, false), Contact::AddContact);
    }

    /// 载具（非角色）→ 跳过。
    #[test]
    fn vehicle_other_skips() {
        let ctx = Context {
            self_width: 0.5,
            self_z: 0.0,
            self_next_x: 0.0,
            self_next_y: 0.0,
            max_weapon_range: 0.3,
        };
        let other = Body {
            next_x: 0.0,
            next_y: 0.0,
            z: 0.0,
            width: 0.5,
        };
        // self 是角色，other 是载具但不是角色 → Skip
        assert_eq!(contact(&ctx, &other, true, false, true), Contact::Skip);
    }
}
