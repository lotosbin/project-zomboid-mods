package zbseparaterust.test;

/**
 * 假的 {@code separate()} 目标。
 *
 * <p>方法形状与 vanilla 完全一致：<b>实例方法、void 返回、无参数</b>。
 *
 * <p>刻意只保留 {@link #separate()} 这一个方法。ByteBuddy 的
 * {@code MethodDelegation} 会对被改写类型的<b>所有</b>方法生效，
 * 如果类里还有别的方法，就得给它们也配代理方法，测试就乱了。
 * 状态用静态字段承载，避免引入第二个方法。
 */
public class DelegationTarget {
    /** 记录原方法是否被调用过。 */
    public static boolean originalCalled = false;
    /** 记录原方法里累加出来的值。 */
    public static int counter = 0;

    public void separate() {
        originalCalled = true;
        counter += 1;
    }
}
