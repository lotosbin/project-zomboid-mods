package zbseparaterust.test;

import java.lang.instrument.Instrumentation;

/** 只为离线自测提供 {@link Instrumentation}（ZombieBuddy 的 PatchTransformer 需要一个）。 */
public final class TestAgent {
    public static volatile Instrumentation instrumentation;
    private TestAgent() {}
    public static void premain(String args, Instrumentation inst) {
        instrumentation = inst;
    }
}
