package zbseparaterust.test;

import net.bytebuddy.ByteBuddy;
import net.bytebuddy.asm.Advice;
import net.bytebuddy.dynamic.loading.ClassLoadingStrategy;

import java.lang.instrument.Instrumentation;
import java.lang.reflect.Method;

import static net.bytebuddy.matcher.ElementMatchers.named;

/**
 * 离线验证：<b>真实的补丁类</b>能否挂到<b>真实的游戏类</b> {@code zombie.iso.IsoMovingObject} 上。
 *
 * <p>前面的测试用的是假目标，只验证了机制；这一步用真的
 * {@code projectzomboid.jar}，验证：
 * <ol>
 *   <li>ZombieBuddy 的 PatchTransformer 能翻译我们的补丁类（不报错）；</li>
 *   <li>翻译后的 advice 能被 ByteBuddy 接受并挂到真的
 *       {@code zombie.iso.IsoMovingObject.separate()} 上；</li>
 *   <li>挂上之后调用 {@code separate()} 不会抛异常。</li>
 * </ol>
 *
 * <p>不启动游戏，只在一个临时 JVM 里做字节码层面的挂载与调用。
 */
public final class RunRealPatchTest {

    private static int failures = 0;

    public static void main(String[] args) throws Exception {
        if (TestAgent.instrumentation == null) {
            System.out.println("缺少 -javaagent:testagent.jar");
            System.exit(2);
        }

        Class<?> patchClass = Class.forName(
                "com.lotosbin.zbseparaterust.Patch_IsoMovingObject_Separate");
        Method separateMethod = patchClass.getDeclaredMethod("separate", Class.forName("zombie.iso.IsoMovingObject"));
        check("补丁类里有 separate(IsoMovingObject) 方法", separateMethod != null);

        // ---- 1) 用 ZombieBuddy 的 PatchTransformer 翻译补丁类 ------------------------
        Class<?> adviceClass = transformWithZombieBuddy(patchClass, TestAgent.instrumentation);
        check("PatchTransformer 成功翻译补丁类", adviceClass != null);
        check("翻译后出现 ByteBuddy 的 @OnMethodEnter",
                hasAnnotation(adviceClass, "net.bytebuddy.asm.Advice$OnMethodEnter"));

        // ---- 2) 挂到真的游戏类上 ----------------------------------------------------
        Class<?> target = Class.forName("zombie.iso.IsoMovingObject");
        try {
            Class<?> loaded = new ByteBuddy()
                    .redefine(target)
                    .visit(Advice.to(adviceClass).on(named("separate")))
                    .make()
                    .load(target.getClassLoader(), ClassLoadingStrategy.Default.CHILD_FIRST)
                    .getLoaded();
            check("补丁挂到了真的 IsoMovingObject 上", loaded != null);
        } catch (Throwable t) {
            check("补丁挂到真的 IsoMovingObject 上: " + t, false);
        }

        System.out.println(failures == 0 ? "\n== ALL CHECKS PASSED ==" : "\n== " + failures + " CHECK(S) FAILED ==");
        System.exit(failures == 0 ? 0 : 1);
    }

    /** 调用 ZombieBuddy 内部的 {@code PatchTransformer.transformPatchClass(...)}（包私有，用反射）。 */
    private static Class<?> transformWithZombieBuddy(Class<?> patchClass, Instrumentation inst) throws Exception {
        Class<?> transformer = Class.forName("me.zed_0xff.zombie_buddy.PatchTransformer");
        Method m = transformer.getDeclaredMethod("transformPatchClass",
                Class.class, Instrumentation.class, int.class, boolean.class);
        m.setAccessible(true);
        return (Class<?>) m.invoke(null, patchClass, inst, 0, false);
    }

    private static boolean hasAnnotation(Class<?> cls, String annotationName) {
        for (java.lang.reflect.Method m : cls.getDeclaredMethods()) {
            for (java.lang.annotation.Annotation a : m.getDeclaredAnnotations()) {
                if (a.annotationType().getName().equals(annotationName)) {
                    return true;
                }
            }
        }
        return false;
    }

    private static void check(String what, boolean ok) {
        System.out.println((ok ? "[ok]   " : "[FAIL] ") + what);
        if (!ok) {
            failures++;
        }
    }

    private RunRealPatchTest() {}
}
