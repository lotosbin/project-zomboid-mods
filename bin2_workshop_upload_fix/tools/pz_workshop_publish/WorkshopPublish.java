// 把 ~/Zomboid/Workshop/<item> 重新提交为工坊更新（只用于已存在 id= 的物品）。
//
// 与同仓库的 WorkshopProbe 的差别：本程序在最后一步会真的调用 n_SubmitItemUpdate。
// 前七步与游戏 SteamWorkshop.SubmitWorkshopItem() 的字节码顺序一致；任何一步返回 false 就中止，
// 不执行提交（未提交的 SetItem* 不会写进 Steam）。
//
// 与游戏内向导的差别：不弹原生确认框（macOS 全屏/无边框时看不见的那个），可直接脚本化。
//
// 等待上传结束的方式：不轮询 n_GetItemUpdateProgress —— 它在程序化提交后一律抛
// RuntimeException: item update wasn't submitted（误报）。成功与否只看 Steam 客户端日志
// workshop_log.txt 里本进程提交后追加的三行：
//   Upload starting for workshop item <id>
//   Uploaded new content ( ManifestID … )
//   Upload finished for workshop item <id> : OK
// 出现 `: OK` 以外的结束状态（如 Invalid Parameter）按失败退出。
//
// 用法：WorkshopPublish <staging 目录> [--dry]
// 退出码：2 参数/环境  3 Steam 未初始化  4 校验未过  5 描述超 8000 字节
//         6 无有效 id（本程序只做更新，不新建）  7 前七步失败  8 提交调用失败
//         9 readWorkshopTxt 失败  10 等待超时  11 日志判失败

import java.io.RandomAccessFile;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

import zombie.core.znet.SteamUtils;
import zombie.core.znet.SteamWorkshop;
import zombie.core.znet.SteamWorkshopItem;

public class WorkshopPublish {

    static final SteamWorkshop SW = SteamWorkshop.instance;
    static int failed = 0;

    static Object call(String name, Class<?>[] sig, Object... args) throws Exception {
        Method m = SteamWorkshop.class.getDeclaredMethod(name, sig);
        m.setAccessible(true);
        try {
            return m.invoke(SW, args);
        } catch (java.lang.reflect.InvocationTargetException e) {
            System.out.println("  " + name + " = EXCEPTION: " + e.getCause());
            failed++;
            return Boolean.FALSE;
        }
    }

    static void must(String name, Class<?>[] sig, Object... args) throws Exception {
        Object r = call(name, sig, args);
        System.out.println("  " + name + " = " + r);
        if (!Boolean.TRUE.equals(r)) failed++;
    }

    static String workshopLogPath() {
        String env = System.getenv("PZ_WORKSHOP_LOG");
        if (env != null && !env.isEmpty()) return env;
        String os = System.getProperty("os.name", "").toLowerCase();
        if (os.contains("win")) {
            return System.getenv("PROGRAMFILES(X86)") + "/Steam/logs/workshop_log.txt";
        }
        if (os.contains("mac")) {
            return System.getProperty("user.home") + "/Library/Application Support/Steam/logs/workshop_log.txt";
        }
        return System.getProperty("user.home") + "/.local/share/Steam/logs/workshop_log.txt";
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.out.println("用法：WorkshopPublish <staging 目录> [--dry]");
            System.exit(2);
        }
        String folder = args[0];
        boolean dry = args.length > 1 && "--dry".equals(args[1]);

        String os = System.getProperty("os.name", "").toLowerCase();
        String javaDir = System.getenv("PZ_JAVA_DIR");
        if (javaDir == null || javaDir.isEmpty()) {
            System.out.println("缺少环境变量 PZ_JAVA_DIR");
            System.exit(2);
        }
        if (os.contains("mac")) {
            System.load(javaDir + "/libZNetJNI.dylib");
        } else if (!os.contains("win")) {
            System.load(javaDir + "/libZNetJNI.so");
        }

        zombie.ZomboidFileSystem.instance.init();
        SteamUtils.init();
        // 必须显式初始化 SteamWorkshop：n_* 系列依赖它的 ZNetWorkshop 单例，
        // 不调用会抛 IllegalStateException: ZNetWorkshop::instance == NULL
        SteamWorkshop.init();
        System.out.println("steamMode = " + SteamUtils.isSteamModeEnabled());
        if (!SteamUtils.isSteamModeEnabled()) {
            System.out.println("Steam 未初始化，退出");
            System.exit(3);
        }

        SteamWorkshopItem item = new SteamWorkshopItem(folder);
        // 构造函数不读 workshop.txt，必须显式调用；返回 false 说明文件缺失或解析失败
        if (!item.readWorkshopTxt()) {
            System.out.println("readWorkshopTxt 失败：" + folder + "/workshop.txt 无法读取或解析");
            System.exit(9);
        }
        String id = item.getID();
        String submitDesc = item.getSubmitDescription();
        int submitBytes = submitDesc.getBytes(StandardCharsets.UTF_8).length;

        System.out.println("folder          = " + folder);
        System.out.println("id              = " + id);
        System.out.println("title           = " + item.getTitle());
        System.out.println("visibility      = " + item.getVisibilityInteger());
        System.out.println("tags            = " + java.util.Arrays.toString(item.getTags().toArray()));
        System.out.println("submitDescription = " + submitDesc.length() + " chars / " + submitBytes + " bytes");
        System.out.println("contentFolder   = " + item.getContentFolder()
                + "  exists=" + new java.io.File(item.getContentFolder()).isDirectory());
        System.out.println("previewImage    = " + item.getPreviewImage()
                + "  exists=" + new java.io.File(item.getPreviewImage()).isFile());

        String err = item.validateContents();
        System.out.println("validateContents= " + err);
        if (err != null) {
            System.out.println("校验未通过，中止（未提交）");
            System.exit(4);
        }
        if (submitBytes > 8000) {
            System.out.println("submitDescription 超过 8000 字节，中止（未提交）");
            System.exit(5);
        }
        if (id == null || !SteamUtils.isValidSteamID(id)) {
            System.out.println("workshop.txt 里没有有效 id=，中止（本程序只做更新，不新建物品）");
            System.exit(6);
        }

        long steamId = SteamUtils.convertStringToSteamID(id);

        // 提交前记住日志长度：之后只看新增的行，不会被历史记录干扰
        Path logPath = Paths.get(workshopLogPath());
        long logOffset = 0;
        if (Files.isRegularFile(logPath)) {
            logOffset = Files.size(logPath);
        } else {
            System.out.println("注意：找不到 Steam 日志 " + logPath + "，上传结果将无法自动确认");
        }

        System.out.println("--- 开始提交 " + (dry ? "(DRY RUN，不提交) " : "") + "---");
        must("n_StartItemUpdate", new Class<?>[]{long.class}, steamId);
        must("n_SetItemTitle", new Class<?>[]{String.class}, item.getTitle());
        must("n_SetItemDescription", new Class<?>[]{String.class}, submitDesc);
        must("n_SetItemVisibility", new Class<?>[]{int.class}, item.getVisibilityInteger());
        must("n_SetItemTags", new Class<?>[]{String[].class}, (Object) item.getSubmitTags());
        must("n_SetItemContent", new Class<?>[]{String.class}, item.getContentFolder());
        must("n_SetItemPreview", new Class<?>[]{String.class}, item.getPreviewImage());

        if (dry) {
            System.out.println("DRY RUN 结束，未调用 n_SubmitItemUpdate");
            System.exit(0);
        }
        if (failed > 0) {
            System.out.println("前七步有 " + failed + " 个失败，中止（未提交）");
            System.exit(7);
        }

        must("n_SubmitItemUpdate", new Class<?>[]{String.class}, "");
        if (failed > 0) {
            System.out.println("n_SubmitItemUpdate 返回 false，更新未提交");
            System.exit(8);
        }

        // 必须保持进程存活到上传结束：Steam 的这次更新由本进程的句柄驱动，
        // 提前退出会让上传被取消。每轮 runLoop() 驱动 Steam 回调，
        // 同时盯 workshop_log.txt 新增的行判成功。
        System.out.println("--- 等待上传结束（盯 " + logPath + "，最多 900 秒） ---");
        String startMark = "Upload starting for workshop item " + id;
        String doneMark = "Upload finished for workshop item " + id;
        boolean sawStart = false;
        for (int i = 0; i < 450; i++) {
            SteamUtils.runLoop();
            if (Files.isRegularFile(logPath)) {
                StringBuilder fresh = new StringBuilder();
                try (RandomAccessFile rf = new RandomAccessFile(logPath.toFile(), "r")) {
                    long len = rf.length();
                    if (len > logOffset) {
                        rf.seek(logOffset);
                        byte[] buf = new byte[(int) (len - logOffset)];
                        rf.readFully(buf);
                        fresh.append(new String(buf, StandardCharsets.UTF_8));
                        logOffset = len;
                    }
                }
                for (String line : fresh.toString().split("\n")) {
                    line = line.trim();
                    if (line.contains(startMark)) sawStart = true;
                    if (line.contains("Uploaded new content")) System.out.println("  日志: " + line);
                    if (line.contains(doneMark)) {
                        System.out.println("  日志: " + line);
                        if (line.endsWith(": OK")) {
                            System.out.println("上传成功（workshop_log.txt : OK）");
                            System.exit(0);
                        }
                        System.out.println("上传失败（workshop_log.txt 状态非 OK）");
                        System.exit(11);
                    }
                }
            }
            if (i > 0 && i % 30 == 0) {
                System.out.println("  t=" + i * 2 + "s 仍在等待"
                        + (sawStart ? "（日志已见 Upload starting）" : "……"));
            }
            Thread.sleep(2000L);
        }
        System.out.println("警告：900 秒内没等到 " + doneMark + "；请人工查看 " + logPath);
        System.exit(10);
    }
}
