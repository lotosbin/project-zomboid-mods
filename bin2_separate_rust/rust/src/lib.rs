//! C ABI 导出层：给 Java（ZombieBuddy 补丁）调用的入口。
//!
//! # 调用形状
//!
//! 一次 `separate()` 要遍历 9 个格子里所有移动物体。逐个跨 FFI 边界会付
//! N 次调用的开销，所以这里采用**批量**：Java 侧把整个候选列表拍平成
//! 一个连续的 float 数组，一次调用进来，Rust 返回每个候选的判定结果。
//!
//! 数组布局（`f32`，stride = 4）：
//! ```text
//! [next_x, next_y, z, width] * count
//! ```
//!
//! 输出（`i32` 数组，长度 = count），与 `separate::Contact` 一一对应：
//! ```text
//! 0 = Skip        跳过这个候选，继续下一个
//! 1 = AddContact  调 AddContact，然后整个方法停止
//! 2 = Stop        不调 AddContact，但整个方法停止
//! 3 = Collide     推移 + collideWith
//! 4 = SpearCheck  需要 Java 侧检查长矛冲刺（那段有副作用）
//! ```
//!
//! 推移后的坐标写回 `out_next_xy`（`f32`，长度 = count*2）。
//!
//! **重要**：vanilla 在 AddContact / Stop 分支里是 `return` 整个方法，
//! 不是"跳过当前候选"。所以 Rust 返回 `Stop` 时，Java 侧必须立刻停止
//! 后续候选的处理——这正是"Stop"与"Skip"要分开的原因。

use std::os::raw::{c_float, c_int};

mod separate;

pub use separate::{Body, Context, Contact, Vec2};

/// 跳过这个候选，继续处理下一个。
pub const CONTACT_SKIP: c_int = 0;
/// 调 `AddContact(self, other)`，然后整个方法停止。
pub const CONTACT_ADD: c_int = 1;
/// 不调 `AddContact`，但整个方法停止。
pub const CONTACT_STOP: c_int = 2;
/// 发生碰撞：推移 + `collideWith`。
pub const CONTACT_COLLIDE: c_int = 3;
/// 需要 Java 侧检查长矛冲刺。
pub const CONTACT_SPEAR_CHECK: c_int = 4;

/// `self` 的类型标志位。
pub const FLAG_SELF_IS_CHARACTER: u64 = 1;

/// 批量接触判定。
///
/// # 参数
///
/// * `bodies` —— 拍平后的候选物体数组，stride 4：`[next_x, next_y, z, width] * count`。
/// * `count` —— 候选数量。
/// * `self_next_x` / `self_next_y` / `self_z` / `self_width` —— 自身状态。
/// * `max_weapon_range` —— 主手武器射程（玩家无武器时 Java 侧传 0.3f）。
/// * `flags` —— 低位是自身标志（`FLAG_SELF_IS_CHARACTER`）；
///   第 16+i 位表示第 i 个候选是否**是角色**；第 32+i 位表示第 i 个候选是否**是载具**。
///   （分两组放，避免和低位的自身标志打架。）
/// * `out_contacts` —— 输出，长度至少 `count`，写接触类型。
/// * `out_next_xy` —— 输出，长度至少 `count*2`，写推移后的 next_x / next_y。
///
/// # 返回值
///
/// 实际写入的候选数量（正常等于 `count`）。返回 0 且 `count>0` 表示失败，
/// 调用方应回退到 vanilla。
///
/// # Safety
///
/// 调用方必须保证：
/// * `bodies` 至少有 `count * 4` 个 f32；
/// * `out_contacts` 至少有 `count` 个 i32；
/// * `out_next_xy` 至少有 `count * 2` 个 f32；
/// * `count >= 0`，且 `count <= 64`（位掩码容量）。
#[no_mangle]
pub unsafe extern "C" fn zb_separate_batch(
    bodies: *const c_float,
    count: c_int,
    self_next_x: c_float,
    self_next_y: c_float,
    self_z: c_float,
    self_width: c_float,
    max_weapon_range: c_float,
    flags: u64,
    out_contacts: *mut c_int,
    out_next_xy: *mut c_float,
) -> c_int {
    if count <= 0 || bodies.is_null() || out_contacts.is_null() || out_next_xy.is_null() {
        return 0;
    }

    let n = count as usize;
    if n > 64 {
        // 位掩码放不下；调用方必须分批。返回 0 表示"什么都没做"，
        // Java 侧会检测到并回退到原生实现。
        return 0;
    }

    let ctx = Context {
        self_width,
        self_z,
        self_next_x,
        self_next_y,
        max_weapon_range,
    };
    let self_is_character = flags & FLAG_SELF_IS_CHARACTER != 0;

    let bodies_slice = std::slice::from_raw_parts(bodies, n * 4);
    let contacts = std::slice::from_raw_parts_mut(out_contacts, n);
    let next_xy = std::slice::from_raw_parts_mut(out_next_xy, n * 2);

    for i in 0..n {
        let b = i * 4;
        let other = Body {
            next_x: bodies_slice[b],
            next_y: bodies_slice[b + 1],
            z: bodies_slice[b + 2],
            width: bodies_slice[b + 3],
        };
        let other_is_character = (flags >> (16 + i)) & 1 == 1;
        let other_is_vehicle = (flags >> (32 + i)) & 1 == 1;

        match separate::contact(
            &ctx,
            &other,
            self_is_character,
            other_is_character,
            other_is_vehicle,
        ) {
            Contact::Skip => {
                contacts[i] = CONTACT_SKIP;
            }
            Contact::AddContact => {
                contacts[i] = CONTACT_ADD;
            }
            Contact::Stop => {
                contacts[i] = CONTACT_STOP;
            }
            Contact::SpearCheck => {
                contacts[i] = CONTACT_SPEAR_CHECK;
            }
            Contact::Collide => {
                contacts[i] = CONTACT_COLLIDE;
                let dx = ctx.self_next_x - other.next_x;
                let dy = ctx.self_next_y - other.next_y;
                let dist = Vec2::new(dx, dy).length();
                let twidth = ctx.self_width + other.width;
                let (nx, ny) = separate::push_offset(&ctx, &other, twidth, dist);
                next_xy[i * 2] = nx;
                next_xy[i * 2 + 1] = ny;
            }
        }
    }

    count
}

/// 单体接触判定的薄封装，便于测试与逐个调试。
///
/// # Safety
///
/// 参数含义同 [`zb_separate_batch`]；`out_contact` 需要一个 i32 的空间。
#[no_mangle]
pub unsafe extern "C" fn zb_separate_one(
    next_x: c_float,
    next_y: c_float,
    z: c_float,
    width: c_float,
    self_next_x: c_float,
    self_next_y: c_float,
    self_z: c_float,
    self_width: c_float,
    max_weapon_range: c_float,
    self_is_character: c_int,
    other_is_character: c_int,
    other_is_vehicle: c_int,
    out_contact: *mut c_int,
) -> c_int {
    if out_contact.is_null() {
        return -1;
    }
    let ctx = Context {
        self_width,
        self_z,
        self_next_x,
        self_next_y,
        max_weapon_range,
    };
    let other = Body {
        next_x,
        next_y,
        z,
        width,
    };
    let result = separate::contact(
        &ctx,
        &other,
        self_is_character != 0,
        other_is_character != 0,
        other_is_vehicle != 0,
    );
    *out_contact = match result {
        Contact::Skip => CONTACT_SKIP,
        Contact::AddContact => CONTACT_ADD,
        Contact::Stop => CONTACT_STOP,
        Contact::Collide => CONTACT_COLLIDE,
        Contact::SpearCheck => CONTACT_SPEAR_CHECK,
    };
    0
}

/// 库的 ABI 版本号；Java 侧加载后会核对，避免版本错配导致段错误。
#[no_mangle]
pub extern "C" fn zb_separate_abi_version() -> c_int {
    2
}
