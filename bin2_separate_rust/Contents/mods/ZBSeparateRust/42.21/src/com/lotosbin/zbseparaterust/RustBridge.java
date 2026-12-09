package com.lotosbin.zbseparaterust;

import java.lang.foreign.Arena;
import java.lang.foreign.FunctionDescriptor;
import java.lang.foreign.Linker;
import java.lang.foreign.MemorySegment;
import java.lang.foreign.SymbolLookup;
import java.lang.foreign.ValueLayout;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Rust 原生库的 Java 侧加载器（Java 25 FFM / java.lang.foreign）。
 *
 * <p>设计要点：
 * <ul>
 *   <li><b>不写 JNI</b>：游戏自带 JRE 25，FFM 在 JDK 22 起转正，直接用 {@code java.lang.foreign}。</li>
 *   <li><b>句柄只建一次</b>：{@code downcallHandle} 与 {@code Arena} 都是静态 final，
 *       每次调用重建句柄是 FFM 最常见的性能陷阱。</li>
 *   <li><b>Arena 复用</b>：Java 侧只在需要时分配临时缓冲；批量调用时用一块
 *       复用的 {@code MemorySegment}，避免每次 FFI 都 malloc。</li>
 * </ul>
 *
 * <p>加载失败（库缺失 / ABI 不匹配）时 {@link #isAvailable()} 返回 false，
 * 补丁会整体回退到 vanilla 行为——绝不因为加速模块缺失而让游戏崩。
 */
public final class RustBridge {

    private static final String TAG = "[ZBSeparateRust] ";

    /** 期望的 ABI 版本，与 Rust 侧 {@code zb_separate_abi_version()} 对应。 */
    private static final int EXPECTED_ABI = 2;

    /** 一次批量调用的最大候选数（位掩码容量）。 */
    public static final int MAX_BATCH = 64;

    /** 自身是 IsoGameCharacter 的标志位。 */
    public static final long FLAG_SELF_IS_CHARACTER = 1L;

    /** 第 i 个候选「是角色」的标志位。 */
    public static long flagOtherIsCharacter(int i) {
        return 1L << (16 + i);
    }

    /** 第 i 个候选「是载具」的标志位。 */
    public static long flagOtherIsVehicle(int i) {
        return 1L << (32 + i);
    }

    private static final Linker LINKER = Linker.nativeLinker();

    private static final SymbolLookup LOOKUP;

    private static final MethodHandle H_BATCH;
    private static final MethodHandle H_ONE;
    private static final MethodHandle H_ABI;

    private static final boolean AVAILABLE;
    private static final String LOAD_ERROR;

    /** 可复用的 arena：批量调用期间借用，调用结束即失效。 */
    private static final Arena CALL_ARENA = Arena.ofConfined();

    static {
        boolean ok = false;
        String err = null;
        MethodHandle hBatch = null;
        MethodHandle hOne = null;
        MethodHandle hAbi = null;
        SymbolLookup lookup = null;
        try {
            lookup = openLibrary();
            hBatch = LINKER.downcallHandle(
                    lookup.find("zb_separate_batch").orElseThrow(),
                    FunctionDescriptor.of(
                            ValueLayout.JAVA_INT,      // return: written count
                            ValueLayout.ADDRESS,      // bodies ptr
                            ValueLayout.JAVA_INT,      // count
                            ValueLayout.JAVA_FLOAT,    // self_next_x
                            ValueLayout.JAVA_FLOAT,    // self_next_y
                            ValueLayout.JAVA_FLOAT,    // self_z
                            ValueLayout.JAVA_FLOAT,    // self_width
                            ValueLayout.JAVA_FLOAT,    // max_weapon_range
                            ValueLayout.JAVA_LONG,     // other_flags
                            ValueLayout.ADDRESS,      // out_contacts ptr
                            ValueLayout.ADDRESS));    // out_next_xy ptr
            hOne = LINKER.downcallHandle(
                    lookup.find("zb_separate_one").orElseThrow(),
                    FunctionDescriptor.of(
                            ValueLayout.JAVA_INT,      // return: rc
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_FLOAT,
                            ValueLayout.JAVA_INT,      // self_is_character
                            ValueLayout.JAVA_INT,      // other_is_character
                            ValueLayout.JAVA_INT,      // other_is_vehicle
                            ValueLayout.ADDRESS));    // out_contact ptr
            hAbi = LINKER.downcallHandle(
                    lookup.find("zb_separate_abi_version").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.JAVA_INT));

            int abi = (int) hAbi.invokeExact();
            if (abi != EXPECTED_ABI) {
                throw new IllegalStateException("ABI version mismatch: got " + abi + ", want " + EXPECTED_ABI);
            }
            ok = true;
        } catch (Throwable t) {
            err = t.toString();
        }
        LOOKUP = lookup;
        H_BATCH = hBatch;
        H_ONE = hOne;
        H_ABI = hAbi;
        AVAILABLE = ok;
        LOAD_ERROR = err;
        if (!ok) {
            System.out.println(TAG + "Rust library unavailable, falling back to vanilla separate(): " + err);
        }
    }

    /**
     * 打开原生库。
     *
     * <p>{@code SymbolLookup.libraryLookup(String)} 只交给操作系统加载器按名字找，
     * **不会**去翻 {@code java.library.path}，所以光给一个库名在多数环境下必然失败。
     * 可靠的做法是：先算出本 JAR 所在目录，再拼出库的绝对路径去加载；
     * 找不到时再退回按名字加载（用户手动设了 loader 路径的场合）。
     */
    private static SymbolLookup openLibrary() {
        String libFileName = libraryFileName();
        List<String> tried = new ArrayList<>();

        // 1) 相对本 JAR 的目录
        try {
            java.security.CodeSource cs = RustBridge.class.getProtectionDomain().getCodeSource();
            if (cs != null && cs.getLocation() != null) {
                Path jarDir = Path.of(cs.getLocation().toURI()).getParent();
                if (jarDir != null) {
                    Path lib = jarDir.resolve(libFileName);
                    tried.add(lib.toString());
                    if (Files.isRegularFile(lib)) {
                        return SymbolLookup.libraryLookup(lib.toAbsolutePath().toString(), Arena.global());
                    }
                }
            }
        } catch (Throwable ignored) {
            // 继续尝试下一种方式
        }

        // 2) 按名字交给系统加载器
        tried.add(libFileName);
        try {
            return SymbolLookup.libraryLookup(libFileName, Arena.global());
        } catch (Throwable t) {
            throw new IllegalArgumentException(
                    "Cannot open library " + libFileName + "; tried " + tried, t);
        }
    }

    /** 当前平台的库文件名（含扩展名）。 */
    private static String libraryFileName() {
        String os = System.getProperty("os.name", "").toLowerCase(Locale.ROOT);
        if (os.contains("win")) {
            return "zbseparaterust.dll";
        }
        if (os.contains("mac") || os.contains("darwin")) {
            return "zbseparaterust.dylib";
        }
        return "zbseparaterust.so";
    }

    private RustBridge() {}

    /** Rust 原生库是否加载成功。false 时补丁必须整体走 vanilla 路径。 */
    public static boolean isAvailable() {
        return AVAILABLE;
    }

    /** 加载失败的原因（成功时为 null）。 */
    public static String loadError() {
        return LOAD_ERROR;
    }

    /**
     * 批量接触判定。
     *
     * @param bodies     拍平数据，stride 4：[next_x, next_y, z, width] * count
     * @param count      候选数量（<= {@link #MAX_BATCH}）
     * @param selfNextX  自身下一帧 X
     * @param selfNextY  自身下一帧 Y
     * @param selfZ      自身 Z
     * @param selfWidth  自身宽度
     * @param weaponRange 主手武器射程（无武器时 0.3f）
     * @param flags 位掩码：低位是自身标志（FLAG_SELF_IS_CHARACTER），
     *               第 16+i 位表示第 i 个候选是角色，第 32+i 位表示是载具
     * @param outContacts 输出：0=Skip / 1=AddContact / 2=Stop / 3=Collide / 4=SpearCheck
     * @param outNextX   输出：发生 Collide 的候选的推移后 X
     * @param outNextY   输出：发生 Collide 的候选的推移后 Y
     * @return 实际处理的候选数；返回 0 且 count&gt;0 表示失败，调用方应回退 vanilla
     */
    public static int batch(
            float[] bodies,
            int count,
            float selfNextX, float selfNextY, float selfZ, float selfWidth,
            float weaponRange, long flags,
            int[] outContacts, float[] outNextX, float[] outNextY) {
        if (!AVAILABLE || count <= 0 || count > MAX_BATCH) {
            return 0;
        }
        try (Arena arena = Arena.ofConfined()) {
            // JDK 25 的 FFM：allocate(layout, count) 按元素个数分配，
            // reinterpret 只接受字节数（见 javap java.lang.foreign.MemorySegment）。
            MemorySegment bodySeg = arena.allocate(ValueLayout.JAVA_FLOAT, count * 4);
            MemorySegment contactSeg = arena.allocate(ValueLayout.JAVA_INT, count);
            MemorySegment nextSeg = arena.allocate(ValueLayout.JAVA_FLOAT, count * 2);

            MemorySegment bodyFloats = bodySeg.reinterpret(bodySeg.byteSize());
            for (int i = 0; i < count * 4; i++) {
                bodyFloats.setAtIndex(ValueLayout.JAVA_FLOAT, i, bodies[i]);
            }
            MemorySegment nextFloats = nextSeg.reinterpret(nextSeg.byteSize());
            for (int i = 0; i < count * 2; i++) {
                nextFloats.setAtIndex(ValueLayout.JAVA_FLOAT, i, 0.0f);
            }

            int written = (int) H_BATCH.invokeExact(
                    bodySeg, count,
                    selfNextX, selfNextY, selfZ, selfWidth,
                    weaponRange, flags,
                    contactSeg, nextSeg);

            if (written != count) {
                return 0;
            }

            MemorySegment contactInts = contactSeg.reinterpret(contactSeg.byteSize());
            for (int i = 0; i < count; i++) {
                outContacts[i] = contactInts.getAtIndex(ValueLayout.JAVA_INT, i);
            }
            for (int i = 0; i < count * 2; i++) {
                float v = nextFloats.getAtIndex(ValueLayout.JAVA_FLOAT, i);
                if ((i & 1) == 0) {
                    outNextX[i >> 1] = v;
                } else {
                    outNextY[i >> 1] = v;
                }
            }
            return count;
        } catch (Throwable t) {
            System.out.println(TAG + "batch call failed: " + t);
            return 0;
        }
    }

    /** 单体接触判定，供测试与逐个调试使用。 */
    public static int one(
            float nextX, float nextY, float z, float width,
            float selfNextX, float selfNextY, float selfZ, float selfWidth,
            float weaponRange,
            boolean selfIsCharacter, boolean otherIsCharacter, boolean otherIsVehicle) {
        if (!AVAILABLE) {
            return -1;
        }
        try (Arena arena = Arena.ofConfined()) {
            MemorySegment out = arena.allocate(ValueLayout.JAVA_INT);
            int rc = (int) H_ONE.invokeExact(
                    nextX, nextY, z, width,
                    selfNextX, selfNextY, selfZ, selfWidth,
                    weaponRange,
                    selfIsCharacter ? 1 : 0,
                    otherIsCharacter ? 1 : 0,
                    otherIsVehicle ? 1 : 0,
                    out);
            if (rc != 0) {
                return -1;
            }
            return out.get(ValueLayout.JAVA_INT, 0);
        } catch (Throwable t) {
            System.out.println(TAG + "one call failed: " + t);
            return -1;
        }
    }

    /** 供测试用：句柄是否可用（避免暴露内部类型给测试）。 */
    static boolean handlesReady() {
        return H_BATCH != null && H_ONE != null && H_ABI != null && LOOKUP != null;
    }
}
