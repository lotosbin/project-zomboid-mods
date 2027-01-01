package zbseparaterust.test;

import me.zed_0xff.zombie_buddy.Patch;

/**
 * 验证 ZombieBuddy 的 <b>advice + skipOn</b> 能否作用于
 * <b>实例方法 + void 返回</b>，并拿到 {@code this}。
 *
 * <p>为什么用 advice 而不是 delegation：
 * {@code separate()} 返回 void，所以「跳过原方法」与「整体替换原方法」等价。
 * 而 delegation（{@code isAdvice = false}）在 ZombieBuddy 2.3.4 上对实例方法
 * 绑定失败——{@code MethodDelegation} 与 redefine 语义不兼容，
 * 会抛 {@code None of [...] allows for delegation}（rebase 才能绑上）。
 * advice 路径是 2.3.4 上被 ZBBetterFPS 等现成模组验证过的。
 */
public class DelegationPatch {

    /** advice 被调用的次数。 */
    public static int patchCalls = 0;
    /** 决定跳过原方法的次数。 */
    public static int skipCalls = 0;

    @Patch.OnEnter(skipOn = true)
    public static boolean separate(@Patch.This Object self) {
        patchCalls++;
        skipCalls++;
        return true; // 跳过原方法
    }
}
