package com.lotosbin.zbseparaterust;

import me.zed_0xff.zombie_buddy.Patch;

import zombie.CollisionManager;
import zombie.iso.IsoGridSquare;
import zombie.iso.IsoMovingObject;

import java.util.ArrayList;

/**
 * ZombieBuddy 补丁：把 {@code IsoMovingObject.separate()} 的几何判定交给 Rust。
 *
 * <h2>为什么用 advice + skipOn，而不是 delegation</h2>
 *
 * <p>{@code separate()} 返回 void，所以「跳过原方法」与「整体替换原方法」在语义上等价。
 *
 * <p>而 delegation（{@code isAdvice = false}）在 ZombieBuddy <b>2.3.4</b> 上
 * 对实例方法绑定失败：{@code MethodDelegation} 与 {@code redefine} 语义不兼容，
 * 会抛 {@code IllegalArgumentException: None of [...] allows for delegation}
 * （只有 {@code rebase} 才能绑上，而 ZombieBuddy 用的是 redefine）。
 * 这一条在 {@code test/run_delegation_test.sh} 里有专门验证。
 * advice 路径则是 2.3.4 上被 ZBBetterFPS 等现成模组验证过的。
 *
 * <h2>vanilla 的分支语义（javap 偏移 334..491）</h2>
 *
 * <p>关键点：AddContact 分支末尾是 {@code return} <b>整个方法</b>（偏移 368），
 * 不是"跳过当前候选"。所以 Rust 返回 STOP 时必须立刻停止处理后续候选。
 * 碰撞阈值是 {@code len < twidth}（偏移 486），武器射程只门控长矛冲刺检查。
 *
 * <h2>回退策略</h2>
 *
 * <ul>
 *   <li>Rust 库加载失败 → 返回 {@code false}，原方法照常执行。</li>
 *   <li>候选数超过批量上限 → 返回 {@code false}，回退 vanilla。</li>
 *   <li>Rust 调用抛异常 → 打印一行日志，返回 {@code false}。</li>
 * </ul>
 */
@Patch(className = "zombie.iso.IsoMovingObject", methodName = "separate")
public final class Patch_IsoMovingObject_Separate {

    /** 批量调用的候选上限，与 Rust 侧的位掩码容量一致。 */
    private static final int MAX_BATCH = 64;

    // 与 Rust 侧的 CONTACT_* 对应
    private static final int CONTACT_SKIP = 0;
    private static final int CONTACT_ADD = 1;
    private static final int CONTACT_STOP = 2;
    private static final int CONTACT_COLLIDE = 3;
    private static final int CONTACT_SPEAR_CHECK = 4;

    /** 复用缓冲，避免每次调用都分配（separate() 每僵尸每帧都要跑）。 */
    private static final ThreadLocal<float[]> BODY_BUF = new ThreadLocal<float[]>() {
        @Override
        protected float[] initialValue() {
            return new float[MAX_BATCH * 4];
        }
    };
    private static final ThreadLocal<int[]> CONTACT_BUF = new ThreadLocal<int[]>() {
        @Override
        protected int[] initialValue() {
            return new int[MAX_BATCH];
        }
    };
    private static final ThreadLocal<float[]> NEXTX_BUF = new ThreadLocal<float[]>() {
        @Override
        protected float[] initialValue() {
            return new float[MAX_BATCH];
        }
    };
    private static final ThreadLocal<float[]> NEXTY_BUF = new ThreadLocal<float[]>() {
        @Override
        protected float[] initialValue() {
            return new float[MAX_BATCH];
        }
    };
    private static final ThreadLocal<IsoMovingObject[]> CAND_BUF = new ThreadLocal<IsoMovingObject[]>() {
        @Override
        protected IsoMovingObject[] initialValue() {
            return new IsoMovingObject[MAX_BATCH];
        }
    };

    /** 统计：成功走 Rust 的调用次数。 */
    public static long rustCalls = 0;
    /** 统计：回退到 vanilla 的次数。 */
    public static long fallbackCalls = 0;

    @Patch.OnEnter(skipOn = true)
    public static boolean separate(@Patch.This IsoMovingObject self) {
        if (!RustBridge.isAvailable()) {
            fallbackCalls++;
            return false; // 让原方法执行
        }

        try {
            if (!runRust(self)) {
                fallbackCalls++;
                return false;
            }
            rustCalls++;
            return true; // 已自己完成，跳过原方法
        } catch (Throwable t) {
            // 任何异常都必须回退到 vanilla，绝不能让加速模块把游戏搞崩
            fallbackCalls++;
            System.out.println("[ZBSeparateRust] falling back to vanilla: " + t);
            return false;
        }
    }

    /**
     * 用 Rust 完成一次 {@code separate()} 的几何部分。
     *
     * @return true 表示已由 Rust 完成；false 表示需要回退到 vanilla。
     */
    private static boolean runRust(IsoMovingObject self) {
        // 与 vanilla 一致的前置检查（字节码偏移 0..15）
        if (!self.isSolidForSeparate() || !self.isPushableForSeparate()) {
            return true; // vanilla 在这里直接 return，什么都不做
        }

        IsoGridSquare current = self.getCurrentSquare();
        if (current == null) {
            return true; // vanilla: currentSquare == null 时整个循环体跳过
        }

        // vanilla 偏移 16..48：thisChr / thisPlyr / thisZombie
        zombie.characters.IsoGameCharacter thisChr = (zombie.characters.IsoGameCharacter)
                (self instanceof zombie.characters.IsoGameCharacter ? self : null);
        zombie.characters.IsoPlayer thisPlyr = (zombie.characters.IsoPlayer)
                (self instanceof zombie.characters.IsoPlayer ? self : null);

        float selfZ = self.getZ();
        float selfNextX = self.getNextX();
        float selfNextY = self.getNextY();
        float selfWidth = self.getWidth();

        // 主手武器射程（vanilla 偏移 131..161：无武器时用 0.3f）
        float weaponRange = 0.3f;
        if (thisPlyr != null && thisPlyr.getPrimaryHandItem() instanceof zombie.inventory.types.HandWeapon) {
            weaponRange = ((zombie.inventory.types.HandWeapon) thisPlyr.getPrimaryHandItem()).getMaxRange();
        }

        // 收集候选：把周围 9 个格子里的移动物体拍平
        float[] bodies = BODY_BUF.get();
        int[] contacts = CONTACT_BUF.get();
        float[] nextX = NEXTX_BUF.get();
        float[] nextY = NEXTY_BUF.get();
        IsoMovingObject[] candidates = CAND_BUF.get();
        long flags = (thisChr != null) ? RustBridge.FLAG_SELF_IS_CHARACTER : 0L;
        int count = 0;

        IsoGridSquare[] surrounding = current.getSurroundingSquares();
        for (int i = 0; i <= 8; i++) {
            IsoGridSquare sq = (i == 8) ? current : surrounding[i];
            if (sq == null) {
                continue;
            }
            ArrayList<IsoMovingObject> moving = sq.getMovingObjects();
            if (moving == null || moving.isEmpty()) {
                continue;
            }
            if (sq != current && current.isBlockedTo(sq)) {
                continue;
            }
            for (int n = 0; n < moving.size(); n++) {
                IsoMovingObject obj = moving.get(n);
                if (obj == null || obj == self) {
                    continue;
                }
                if (!obj.isSolidForSeparate()) {
                    continue;
                }
                if (count >= MAX_BATCH) {
                    // 超过批量上限：回退，不做部分处理
                    return false;
                }
                int b = count * 4;
                bodies[b] = obj.getNextX();
                bodies[b + 1] = obj.getNextY();
                bodies[b + 2] = obj.getZ();
                bodies[b + 3] = obj.getWidth();
                candidates[count] = obj;
                // 供 Rust 做分支选择（vanilla 偏移 334..351）
                if (obj instanceof zombie.characters.IsoGameCharacter) {
                    flags |= RustBridge.flagOtherIsCharacter(count);
                }
                if (obj instanceof zombie.vehicles.BaseVehicle) {
                    flags |= RustBridge.flagOtherIsVehicle(count);
                }
                count++;
            }
        }

        if (count == 0) {
            return true;
        }

        int written = RustBridge.batch(
                bodies, count,
                selfNextX, selfNextY, selfZ, selfWidth,
                weaponRange, flags,
                contacts, nextX, nextY);
        if (written != count) {
            return false;
        }

        // 处理 Rust 判定出的结果
        for (int i = 0; i < count; i++) {
            int c = contacts[i];
            if (c == CONTACT_SKIP) {
                continue;
            }
            IsoMovingObject obj = candidates[i];

            if (c == CONTACT_ADD) {
                // 调 AddContact，然后**整个方法停止**（vanilla 偏移 359..368）
                CollisionManager.instance.AddContact(self, obj);
                return true;
            }
            if (c == CONTACT_STOP) {
                // 不调 AddContact，但**整个方法停止**（vanilla 偏移 368 的 return）
                return true;
            }
            if (c == CONTACT_COLLIDE) {
                // 推移 + collideWith（vanilla 偏移 1091..1148）
                self.setNextX(nextX[i]);
                self.setNextY(nextY[i]);
                self.collideWith(obj);
                continue;
            }
            if (c == CONTACT_SPEAR_CHECK) {
                // 长矛冲刺检查（vanilla 偏移 377..485）：这段有副作用，留在 Java。
                // 只有玩家持矛、冲刺够久、且从背后命中才触发。
                if (trySpearCharge(thisPlyr, obj, weaponRange)) {
                    return true; // vanilla 在这里 return
                }
                // 否则按 vanilla 的碰撞阈值继续（此处 len >= twidth，不碰撞）
                continue;
            }
        }
        return true;
    }

    /**
     * 长矛冲刺检查，对应 vanilla 字节码偏移 377..485。
     *
     * <p>触发条件：玩家持矛（非 FAKE_SPEAR）、冲刺时间 >= 70、
     * 与目标的夹角 > 150 度、且距离 < twidth + weaponRange。
     *
     * @return true 表示触发了冲刺（vanilla 会 return 整个方法）
     */
    private static boolean trySpearCharge(
            zombie.characters.IsoPlayer thisPlyr,
            IsoMovingObject obj,
            float weaponRange) {

        if (thisPlyr == null) {
            return false;
        }
        if (thisPlyr.getBumpedChr() == obj) {
            return false;
        }
        if (thisPlyr.getBeenSprintingFor() < 70.0f) {
            return false;
        }
        if (zombie.inventory.types.WeaponType.getWeaponType(thisPlyr)
                != zombie.inventory.types.WeaponType.SPEAR) {
            return false;
        }
        if (thisPlyr.getPrimaryHandItem() == null
                || thisPlyr.getPrimaryHandItem().hasTag(zombie.scripting.objects.ItemTag.FAKE_SPEAR)) {
            return false;
        }

        // 夹角 > 150 度（vanilla 偏移 401..415 用 angleBetween 与 2.6179938 比较）
        zombie.iso.Vector2 forward = thisPlyr.getForwardDirection();
        zombie.iso.Vector2 delta = new zombie.iso.Vector2(
                thisPlyr.getNextX() - obj.getNextX(),
                thisPlyr.getNextY() - obj.getNextY());
        float angle = forward.angleBetween(delta);
        if (angle <= 2.6179938155736564d) {
            return false;
        }

        thisPlyr.reportEvent("ChargeSpearConnect");
        thisPlyr.setAttackType(zombie.AttackType.CHARGE);
        thisPlyr.setAttackStarted(true);
        thisPlyr.setVariable("StartedAttackWhileSprinting", true);
        thisPlyr.setBeenSprintingFor(0.0f);
        return true;
    }
}
