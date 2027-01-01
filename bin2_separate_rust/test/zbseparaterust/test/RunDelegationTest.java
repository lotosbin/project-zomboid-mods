package zbseparaterust.test;

import net.bytebuddy.ByteBuddy;
import net.bytebuddy.asm.Advice;
import net.bytebuddy.dynamic.loading.ClassLoadingStrategy;

import java.lang.instrument.Instrumentation;
import java.lang.reflect.Method;

import static net.bytebuddy.matcher.ElementMatchers.named;

/**
 * 离线验证：ZombieBuddy 的 advice + skipOn 能否作用于
 * <b>实例方法 + void 返回</b>，并拿到 {@code this}。
 *
 * <p>做法与仓库里 {@code ZBWorkshopUploadFix} 的离线自测一致：
 * <ol>
 *   <li>用 ZombieBuddy 自己的 {@code PatchTransformer} 把 {@code @Patch.*} 别名注解
 *       翻译成 ByteBuddy 的 {@code Advice.*}；</li>
 *   <li>把翻译后的 advice 挂到假的 {@link DelegationTarget#separate()} 上；</li>
 *   <li>调用它，确认 (a) advice 执行了、(b) 原方法被跳过（skipOn 生效）。</li>
 * </ol>
 */
public final class RunDelegationTest {

    private static int failures = 0;

    public static void main(String[] args) throws Exception {
        if (TestAgent.instrumentation == null) {
            System.out.println("缺少 -javaagent:testagent.jar");
            System.exit(2);
        }

        // ---- 1) 用 ZombieBuddy 的 PatchTransformer 翻译补丁类 ------------------------
        Class<?> adviceClass = transformWithZombieBuddy(
                DelegationPatch.class, TestAgent.instrumentation);
        check("PatchTransformer 返回补丁类", adviceClass != null
                && adviceClass.getName().endsWith("DelegationPatch"));
        check("补丁方法上出现 ByteBuddy 的 @OnMethodEnter",
                hasAnnotation(adviceClass, "net.bytebuddy.asm.Advice$OnMethodEnter"));
        check("补丁参数上出现 ByteBuddy 的 @This",
                hasParameterAnnotation(adviceClass, "net.bytebuddy.asm.Advice$This"));

        // ---- 2) 把 advice 挂到假目标上，调用它 ---------------------------------------
        DelegationTarget.originalCalled = false;
        DelegationTarget.counter = 0;
        DelegationPatch.patchCalls = 0;
        DelegationPatch.skipCalls = 0;

        Object target = new ByteBuddy()
                .redefine(DelegationTarget.class)
                .visit(Advice.to(adviceClass).on(named("separate")))
                .make()
                .load(DelegationTarget.class.getClassLoader(), ClassLoadingStrategy.Default.CHILD_FIRST)
                .getLoaded()
                .getDeclaredConstructor()
                .newInstance();

        target.getClass().getMethod("separate").invoke(target);

        check("advice 代码执行了", DelegationPatch.patchCalls == 1);
        check("skipOn 生效：原方法被跳过", !DelegationTarget.originalCalled);
        check("原方法确实没被执行", DelegationTarget.counter == 0);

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

    private static boolean hasParameterAnnotation(Class<?> cls, String annotationName) {
        for (java.lang.reflect.Method m : cls.getDeclaredMethods()) {
            for (java.lang.annotation.Annotation[] arr : m.getParameterAnnotations()) {
                for (java.lang.annotation.Annotation a : arr) {
                    if (a.annotationType().getName().equals(annotationName)) {
                        return true;
                    }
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

    private RunDelegationTest() {}
}
