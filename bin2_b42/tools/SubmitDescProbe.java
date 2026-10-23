// ★ 提交串字节数探针（★ 权威口径：直接调游戏引擎、★ 不自己估）
//
// ★★ 为什么必须有它：★ 仓库里原来的 bin2_workshop_upload_fix/tools/pz_workshop_probe/WorkshopProbe.java
//   **从不调 validateContents()** ⇒ 它的 modIds 永远是空的 ⇒ 它报的数字偏小。
//   ★★ 2026-10-19 橙子社区经济模组就是这么栽的：探针报 7900、Steam 实收 8015 被回 EResult 8。
//
// ★ 复刻 WorkshopSubmitScreen.lua:122 的真实顺序：
//   1) item:validateContents()      ← ★★ 这一步才把每个模组的 id 收进 modIds
//   2) item:getSubmitDescription()  ← ★★ 这时才带上 Mod ID 行
//
// ★★ Mod ID 行数 ≠ 模组目录数：★ validateModFolder 遍历每个模组目录下的每个版本子目录，
//   版本号落在 [minRequiredVersion, 当前游戏版本] 区间内的都算一行（contains 去重）。
//   ★ 本物品 4 个模组目录 ⇒ 7 行 ⇒ 提交串 6848 字节。
//
// ★ 编译与运行（★ 坑：游戏 class 版本 69.0、★ 必须 JDK 25）：
//   JAVAC="$HOME/Library/Java/JavaVirtualMachines/temurin-25.jdk/Contents/Home/bin/javac"
//   GJ="/Users/liubinbin/Library/Application Support/Steam/steamapps/common/ProjectZomboid/Project Zomboid.app/Contents/Java"
//   "$JAVAC" -nowarn -cp "$GJ/projectzomboid.jar" -d /tmp/probeout bin2_b42/tools/SubmitDescProbe.java
//   ★ 路径必须在 ~/Zomboid/Workshop/<目录> 下（ZomboidFileSystem.validatePrefix 拒绝别处）
//   ★ staging 里要放 preview.png（validateContents 先校验它、★ 缺了会提前返回）
//   cd "$GJ" && PZ_JAVA_DIR="$GJ" "$GJ/../PlugIns/jre-aarch64/Contents/Home/bin/java" \
//     -Djava.library.path="$GJ" -Dzomboid.steam=1 -Djava.awt.headless=true \
//     --enable-native-access=ALL-UNNAMED -cp "$GJ/projectzomboid.jar:/tmp/probeout" \
//     SubmitDescProbe ~/Zomboid/Workshop/bin2_b42

import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

/**
 * ★ 提交串字节数探针（★ 复刻 WorkshopSubmitScreen.lua 的真实顺序）
 *
 * ★★ 为什么要自己写一个：★ 仓库里那个 WorkshopProbe 只读 workshop.txt、
 *   **从不调 validateContents()** ⇒ modIds 永远是空的 ⇒ 它报的数字偏小。
 *   2026-10-19 的事故就是这么来的（探针报 7900、实际提交 8015 被 Steam 拒）。
 *
 * ★★ 真实顺序（WorkshopSubmitScreen.lua:122 / :843）：
 *   1) item:validateContents()          ← ★★ 这一步才把 Mod ID 收进 modIds
 *   2) item:getSubmitDescription()     ← ★★ 这时才带上 Mod ID 行
 *   3) n_SetItemDescription(submitDescription)
 */
public class SubmitDescProbe {

    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.out.println("用法: SubmitDescProbe <待上传目录>");
            System.exit(2);
        }
        String folder = args[0];

        // ★ 与仓库那个探针同样的初始化顺序（★ 否则 ZomboidFileSystem.base 是 null）
        String javaDir = System.getenv("PZ_JAVA_DIR");
        String libName = System.getProperty("os.name", "").toLowerCase().contains("mac")
                ? "/libZNetJNI.dylib" : "/libZNetJNI.so";
        if (javaDir != null) {
            System.load(javaDir + libName);
        }
        zombie.ZomboidFileSystem.instance.init();
        zombie.core.znet.SteamUtils.init();
        zombie.core.znet.SteamWorkshop.init();

        Class<?> itemCls = Class.forName("zombie.core.znet.SteamWorkshopItem");
        Object item = itemCls.getConstructor(String.class).newInstance(folder);

        Method read = itemCls.getMethod("readWorkshopTxt");
        System.out.println("readWorkshopTxt       = " + read.invoke(item));

        // ★★★ 关键一步：★ 游戏在提交前会先调它，★ 它才把每个模组的 id 收进 modIds
        Method validate = itemCls.getMethod("validateContents");
        Object err = validate.invoke(item);
        System.out.println("validateContents      = " + err + (err == null ? "  (OK)" : "  (报错!)"));

        java.lang.reflect.Field mf = itemCls.getDeclaredField("modIds");
        mf.setAccessible(true);
        java.util.List<?> ids = (java.util.List<?>) mf.get(item);
        System.out.println("modIds.size()         = " + ids.size());
        int i = 0;
        for (Object id : ids) {
            String line = "\nMod ID: " + id;
            System.out.println("   [" + (i++) + "] " + line + "   = " + line.getBytes(java.nio.charset.StandardCharsets.UTF_8).length + " B");
        }

        Method getDesc = itemCls.getMethod("getDescription");
        String desc = (String) getDesc.invoke(item);
        Method getSubmit = itemCls.getMethod("getSubmitDescription");
        String submit = (String) getSubmit.invoke(item);

        int descB = desc.getBytes(java.nio.charset.StandardCharsets.UTF_8).length;
        int subB = submit.getBytes(java.nio.charset.StandardCharsets.UTF_8).length;
        System.out.println("description           = " + descB + " B / " + desc.length() + " 字符");
        System.out.println("submitDescription     = " + subB + " B / " + submit.length() + " 字符");
        System.out.println("★ 提交串             = " + subB + " 字节 / 上限 8000 ⇒ 余 " + (8000 - subB) + " 字节");
        if (subB > 8000) {
            System.out.println("✗ 超过上限！Steam 会回 EResult 8 Invalid Parameter");
        }
        System.out.println("--- 追加的部分（Workshop ID 行 + Mod ID 行）---");
        System.out.println(submit.substring(Math.min(desc.length(), submit.length())));
    }
}
