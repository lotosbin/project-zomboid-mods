// 用**游戏自己的 Kahlua Lua VM** 复算「模组搜索框能不能搜到某个名字」。
//
// 起因(10-24 01:3x):@QQ运营 指出 —— 游戏内模组搜索框的判定是
//   media/lua/client/OptionScreens/ModSelector/ModSelectorModel.lua:190-200
//     string.find(string.lower(modData.modInfo:getName()), searchWord)
//   string.find 是 **Lua 模式匹配(不是全等)** ⇒ 括号 [] () + 是模式语法,
//   所以「搜完整名」可能匹配不到自己,「搜不含魔法字符的子串」一定命中。
//
// 为什么非用游戏自己的 VM:模式匹配的细节(字符类/量词/转义)在各 Lua 实现间有差异,
// 而游戏用的是 Kahlua 这一个方言 ⇒ 只有用游戏自己的 VM 跑,结论才对。
// 本探针走游戏正路:zombie.Lua.LuaManager.init() 起环境 + se.krka.kahlua.integration.LuaCaller 执行。
//
// 用法(cwd 必须是游戏 Java 目录,引擎按相对路径解析 media/):
//   java -cp <out>:<game>/projectzomboid.jar LuaFindProbe "<search>" "<mod name>" ...
import java.io.File;
import java.io.FileReader;
import java.io.Reader;

public class LuaFindProbe {

    public static void main(String[] args) throws Exception {
        if (args.length < 2 || args.length % 2 != 0) {
            System.err.println("用法: LuaFindProbe <search> <name> [<search> <name> ...]");
            System.exit(2);
        }
        System.out.println("cwd = " + new File(".").getAbsolutePath());

        // 起游戏自己的 Lua 环境
        // 必须先初始化 RandStandard,否则 LuaManager.init() → GameClient.<clinit>
        // → ServerOptions.<clinit> → RandAbstract.Next 会 NPE(recipe_probe 里同一坑)
        zombie.ZomboidFileSystem.instance.init();
        zombie.core.random.RandStandard.INSTANCE.init();
        zombie.Lua.LuaManager.init();

        // 待测数据写成一段 Lua
        StringBuilder sb = new StringBuilder();
        sb.append("local DATA = {\n");
        for (int i = 0; i < args.length; i += 2) {
            sb.append("  {search=").append(quote(args[i]))
              .append(", name=").append(quote(args[i + 1])).append("},\n");
        }
        sb.append("}\n");
        sb.append("local out = {}\n");
        sb.append("local hit, miss = 0, 0\n");
        sb.append("for _, d in ipairs(DATA) do\n");
        // 与 ModSelectorModel.lua:190-200 同语义:两边都 lower,再 string.find
        sb.append("  local ok = string.find(string.lower(d.name), string.lower(d.search)) ~= nil\n");
        sb.append("  if ok then hit = hit + 1; out[#out+1] = 'HIT\\t' .. d.search .. '\\t<= ' .. d.name\n");
        sb.append("  else miss = miss + 1; out[#out+1] = 'MISS\\t' .. d.search .. '\\t<= ' .. d.name end\n");
        sb.append("end\n");
        sb.append("out[#out+1] = '---- HIT ' .. hit .. ' / MISS ' .. miss .. ' / TOTAL ' .. (hit + miss) .. ' ----'\n");
        // 结果写进全局,Java 侧读(Kahlua 的 print 在 headless 下不一定到 stdout)
        sb.append("PROBE_RESULT = table.concat(out, '\\n')\n");

        File f = new File("probe_input.lua");
        java.io.PrintWriter pw = new java.io.PrintWriter(f, "UTF-8");
        pw.print(sb);
        pw.close();

        se.krka.kahlua.vm.KahluaTable env = zombie.Lua.LuaManager.env;
        se.krka.kahlua.vm.KahluaThread thread = zombie.Lua.LuaManager.thread;
        se.krka.kahlua.integration.LuaCaller caller =
                new se.krka.kahlua.integration.LuaCaller(zombie.Lua.LuaManager.converterManager);

        // 载入并执行
        Reader r = new java.io.InputStreamReader(new java.io.FileInputStream(f), java.nio.charset.StandardCharsets.UTF_8);
        se.krka.kahlua.vm.LuaClosure closure =
                se.krka.kahlua.luaj.compiler.LuaCompiler.loadis(r, "probe_input.lua", env);
        r.close();
        closure.env = env;
        caller.pcall(thread, closure, new Object[] {});

        // 从全局取结果并打印到 stdout
        Object res = env.rawget("PROBE_RESULT");
        java.io.PrintStream out = new java.io.PrintStream(
                new java.io.FileOutputStream(java.io.FileDescriptor.out), true, "UTF-8");
        if (res == null) {
            out.println("(PROBE_RESULT 为 nil -- 脚本没跑完)");
        } else {
            out.println(res.toString());
        }
        out.flush();
        f.delete();
    }

    /**
     * 把任意字符串转成**纯 ASCII** 的 Lua 字面量(非 ASCII 字符用 \ddd 十进制转义)。
     * 理由:Kahlua 编译 Lua 源时按字节处理,中文会变乱码 ⇒ 探针的 Lua 源码必须全 ASCII,
     * 中文用 \ddd 转义交给 Lua 自己解码(这样 string.lower / string.find 拿到的是真中文)。
     */
    private static String quote(String s) {
        StringBuilder sb = new StringBuilder();
        sb.append('"');
        for (byte b : s.getBytes(java.nio.charset.StandardCharsets.UTF_8)) {
            int c = b & 0xFF;
            if (c == '\\') sb.append("\\\\");
            else if (c == '"') sb.append("\\\"");
            else if (c >= 0x20 && c < 0x7F) sb.append((char) c);
            else sb.append('\\').append(String.format("%03d", c));
        }
        sb.append('"');
        return sb.toString();
    }
}
