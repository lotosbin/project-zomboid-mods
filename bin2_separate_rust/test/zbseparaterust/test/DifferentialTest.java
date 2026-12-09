package zbseparaterust.test;

import com.lotosbin.zbseparaterust.RustBridge;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * 差分回放测试：Java 原生实现 vs Rust 实现。
 *
 * <p>这是本项目最重要的一道验证。Rust 侧的几何判定必须与 vanilla
 * {@code IsoMovingObject.separate()} 的字节码**逐位一致**，否则联机时会出现
 * 玩家与僵尸穿插位置漂移。
 *
 * <p>做法：
 * <ol>
 *   <li>用固定种子的伪随机数发生器生成大量候选组合。</li>
 *   <li>对每组输入，分别跑 <b>Java 原生重算</b>（照抄 vanilla 字节码的公式）
 *       和 <b>Rust 实现</b>。</li>
 *   <li>比对判定结果与推移后的坐标，要求完全相等。</li>
 * </ol>
 *
 * <p>{@link #vanillaContact} 里是照着 {@code javap -c} 出来的字节码
 * 逐条翻译的公式，与 Rust 侧 {@code separate::contact} 是独立的两份实现，
 * 因此这个对比能真正抓出"两边理解不一致"的问题。
 */
public final class DifferentialTest {

    // 与 Rust 侧的 CONTACT_* 对应
    private static final int SKIP = 0;
    private static final int ADD = 1;
    private static final int STOP = 2;
    private static final int COLLIDE = 3;
    private static final int SPEAR = 4;

    /**
     * vanilla 侧公式：照抄 {@code separate()} 字节码偏移 198..491。
     */
    static int vanillaContact(
            float selfNextX, float selfNextY, float selfZ, float selfWidth,
            float weaponRange,
            float oNextX, float oNextY, float oZ, float oWidth,
            boolean selfIsChar, boolean oIsChar, boolean oIsVehicle) {

        // 偏移 218..238：Z 轴早退
        float dz = selfZ - oZ;
        if (dz < -0.3f || dz > 0.3f) {
            return SKIP;
        }

        // 偏移 280..290：twidth
        float twidth = selfWidth + oWidth;

        // 偏移 292..332：len = Vector2.getLength()
        float dx = selfNextX - oNextX;
        float dy = selfNextY - oNextY;
        float len = (float) Math.sqrt((double) (dx * dx + dy * dy));

        // 偏移 334..368：AddContact 路径
        //   thisChr == null  ||  (objChr == null && !(obj instanceof BaseVehicle))
        // 命中后无论如何都 return 整个方法
        if (!selfIsChar || (!oIsChar && !oIsVehicle)) {
            if (len < twidth) {
                return ADD;   // 调 AddContact 后 return
            }
            return STOP;      // 不调但也 return
        }

        // 偏移 369..374：other 是载具但不是角色 → 跳过这个候选
        if (!oIsChar) {
            return SKIP;
        }

        // 偏移 486..491：碰撞阈值是 len < twidth（不是 twidth + range）
        if (len < twidth) {
            return COLLIDE;
        }

        // 偏移 390..398：len < twidth + weaponRange → 长矛冲刺检查
        if (len < twidth + weaponRange) {
            return SPEAR;
        }

        return SKIP;
    }

    /** vanilla 侧推移公式：偏移 1091..1144。 */
    static float[] vanillaPush(
            float selfNextX, float selfNextY,
            float oNextX, float oNextY,
            float selfWidth, float oWidth, float len) {
        float twidth = selfWidth + oWidth;
        float dx = selfNextX - oNextX;
        float dy = selfNextY - oNextY;

        // Vector2.setLength：先 normalize 再乘
        // normalize: lenSq = x*x+y*y; PZMath.equal(lenSq,1e-5,1e-5) -> abs(1e-5-lenSq)<1e-5
        float lenSq = dx * dx + dy * dy;
        float nx = dx;
        float ny = dy;
        if (!(Math.abs(1.0e-5f - lenSq) < 1.0e-5f)) {
            if (lenSq == 0.0f) {
                nx = 0.0f;
                ny = 0.0f;
            } else {
                float l = (float) Math.sqrt((double) lenSq);
                nx = dx / l;
                ny = dy / l;
            }
        }
        float target = (len - twidth) / 8.0f;
        float tempoX = nx * target;
        float tempoY = ny * target;
        return new float[] { selfNextX - tempoX, selfNextY - tempoY };
    }

    public static void main(String[] args) {
        if (!RustBridge.isAvailable()) {
            System.out.println("FAIL: Rust library unavailable: " + RustBridge.loadError());
            System.exit(1);
        }
        System.out.println("Rust library loaded, ABI ok");

        int cases = 0;
        int mismatches = 0;
        List<String> failures = new ArrayList<>();

        // 固定种子，保证可复现
        Random rnd = new Random(20261209L);

        for (int iter = 0; iter < 300_000; iter++) {
            float selfNextX = (rnd.nextFloat() - 0.5f) * 20.0f;
            float selfNextY = (rnd.nextFloat() - 0.5f) * 20.0f;
            float selfZ = (rnd.nextFloat() - 0.5f) * 3.0f;
            float selfWidth = 0.2f + rnd.nextFloat() * 1.0f;
            float weaponRange = rnd.nextFloat() < 0.3f ? 0.3f : rnd.nextFloat() * 3.0f;

            float oNextX = (rnd.nextFloat() - 0.5f) * 20.0f;
            float oNextY = (rnd.nextFloat() - 0.5f) * 20.0f;
            float oZ = (rnd.nextFloat() - 0.5f) * 3.0f;
            float oWidth = 0.2f + rnd.nextFloat() * 1.0f;

            boolean selfIsChar = rnd.nextBoolean();
            boolean oIsChar = rnd.nextBoolean();
            boolean oIsVehicle = rnd.nextBoolean();

            int expected = vanillaContact(selfNextX, selfNextY, selfZ, selfWidth,
                    weaponRange, oNextX, oNextY, oZ, oWidth, selfIsChar, oIsChar, oIsVehicle);

            int actual = RustBridge.one(oNextX, oNextY, oZ, oWidth,
                    selfNextX, selfNextY, selfZ, selfWidth,
                    weaponRange, selfIsChar, oIsChar, oIsVehicle);

            cases++;
            if (expected != actual) {
                mismatches++;
                if (failures.size() < 10) {
                    failures.add(String.format(
                            "contact mismatch: expected=%d actual=%d self=(%.9f,%.9f,%.9f,w=%.9f,r=%.9f,char=%s) other=(%.9f,%.9f,%.9f,w=%.9f,char=%s,veh=%s)",
                            expected, actual, selfNextX, selfNextY, selfZ, selfWidth,
                            weaponRange, selfIsChar, oNextX, oNextY, oZ, oWidth, oIsChar, oIsVehicle));
                }
                continue;
            }

            // 碰撞时还要比对推移后的坐标
            if (expected == COLLIDE) {
                float dx = selfNextX - oNextX;
                float dy = selfNextY - oNextY;
                float len = (float) Math.sqrt((double) (dx * dx + dy * dy));
                float[] want = vanillaPush(selfNextX, selfNextY, oNextX, oNextY, selfWidth, oWidth, len);

                float[] bodies = new float[] { oNextX, oNextY, oZ, oWidth };
                int[] contacts = new int[1];
                float[] outX = new float[1];
                float[] outY = new float[1];
                long flags = (selfIsChar ? RustBridge.FLAG_SELF_IS_CHARACTER : 0L)
                        | (oIsChar ? RustBridge.flagOtherIsCharacter(0) : 0L)
                        | (oIsVehicle ? RustBridge.flagOtherIsVehicle(0) : 0L);
                int n = RustBridge.batch(bodies, 1, selfNextX, selfNextY, selfZ, selfWidth,
                        weaponRange, flags, contacts, outX, outY);
                if (n != 1 || contacts[0] != COLLIDE) {
                    mismatches++;
                    if (failures.size() < 10) {
                        failures.add("batch push: n=" + n + " contact=" + (contacts.length > 0 ? contacts[0] : -1));
                    }
                    continue;
                }
                if (Float.compare(want[0], outX[0]) != 0 || Float.compare(want[1], outY[0]) != 0) {
                    mismatches++;
                    if (failures.size() < 10) {
                        failures.add(String.format(
                                "push mismatch: want=(%.9f,%.9f) got=(%.9f,%.9f) self=(%.9f,%.9f) other=(%.9f,%.9f) len=%.9f",
                                want[0], want[1], outX[0], outY[0], selfNextX, selfNextY, oNextX, oNextY, len));
                    }
                }
            }
        }

        System.out.println("cases=" + cases + " mismatches=" + mismatches);
        for (String f : failures) {
            System.out.println("  " + f);
        }
        if (mismatches > 0) {
            System.out.println("FAIL");
            System.exit(1);
        }
        System.out.println("PASS: Rust implementation is bit-identical to the vanilla formulas");
    }
}
